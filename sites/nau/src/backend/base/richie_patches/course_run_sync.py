"""
Skip the work that a course run synchronization does for nothing.

Richie 3.5.1 reindexes the course, invalidates the whole CMS page cache and clears the
search cache on every synchronization of a course run, even when the submitted data is
the stored one. The LMS synchronizes a course run on every enrollment, mostly to update
its `enrollment_count`, so each enrollment emptied the cache of every page of the site.

This is a backport of https://github.com/openfun/richie/pull/2883 on the Richie version
we run (`sync_course_run` is unchanged between 3.5.1 and upstream master before that
change). Only the marked blocks differ from upstream's function:

- nothing is done when the data is the stored one;
- when only `enrollment_count` changed (it is not indexed), the course is not
  reindexed and the search cache is kept;
- the setting `RICHIE_COURSE_RUN_SYNC_CLEAR_PAGE_CACHE_ON_ENROLLMENT_COUNT_CHANGE`
  (default `True`, as before) tells whether the cache of the course pages is
  invalidated in that last case. The cache can only be invalidated for the whole site,
  and the count is only displayed on the course page.

Behaviour change to know about: in Richie 3.5.1 the `post_publish` signal does more than
reindex. As `Course` is a django CMS page extension, it also runs `Course.copy_to_public`,
which copies the draft course settings (`code`, `duration`, `effort`, `is_listed`,
`is_self_paced`) and every draft course run of the course to the public page. So every
synchronization used to publish the unpublished changes of those fields as a side effect.
Identical and enrollment-only synchronizations no longer send `post_publish`: unpublished
changes of the course need "Publish", as the page says.

Drop this module when Richie includes that change.
"""

# The body of `sync_course_run` is upstream's one: keep its style for easy comparison.
# pylint: disable=too-many-locals,too-many-branches,too-many-statements

from django.conf import settings
from django.core.cache import caches
from django.db.models import Q

from cms import signals as cms_signals
from cms.models import Page
from rest_framework.exceptions import ValidationError
from richie.apps.courses import api
from richie.apps.courses.exceptions import MissingResourceLinkError
from richie.apps.courses.lms import LMSHandler
from richie.apps.courses.models import Course, CourseRun, CourseRunSyncMode
from richie.apps.courses.utils import normalize_code


def _normalize(value):
    """Compare multiple values without regard to their type and order."""
    return sorted(value) if isinstance(value, (list, set, tuple)) else value


def get_changed_fields(course_runs, data):
    """
    Return the names of the fields of `data` whose value differs from the stored one in at least
    one of the course runs. A value that can not be compared safely counts as a change, so that
    the callers only skip work when they are sure that nothing changed.
    """
    if not data:
        return set()

    changed_fields = set()
    for stored_values in course_runs.values(*data.keys()):
        changed_fields.update(
            field
            for field, value in stored_values.items()
            if _normalize(value) != _normalize(data[field])
        )
    return changed_fields


# Raincoat: pypi package: richie==3.5.1 path: richie/apps/courses/api.py element: sync_course_run
def sync_course_run(data):
    """
    Synchronize a course run from its data (see `richie.apps.courses.api.sync_course_run`).
    """
    # Select LMS from resource link
    resource_link = data.get("resource_link")
    if not resource_link:
        raise MissingResourceLinkError()

    lms = LMSHandler.select_lms(resource_link)
    if lms is None:
        raise ValidationError(
            {"resource_link": ["No LMS configuration found for this resource link."]}
        )
    sync_mode = lms.default_course_run_sync_mode

    target_course_runs = CourseRun.objects.filter(resource_link=resource_link)
    draft_course_runs = target_course_runs.filter(draft_course_run__isnull=True)

    # Clean data before instiating a serializer with it
    cleaned_data = lms.clean_course_run_data(data)
    serializer = lms.get_course_run_serializer(
        cleaned_data, partial=bool(draft_course_runs)
    )

    if serializer.is_valid() is not True:
        raise ValidationError(serializer.errors)
    validated_data = serializer.validated_data

    if draft_course_runs:
        # Remove fields that are protected for update
        validated_data = {
            key: value
            for (key, value) in validated_data.items()
            if key not in lms.configuration.get("COURSE_RUN_SYNC_NO_UPDATE_FIELDS", [])
        }

        for course_run in draft_course_runs.filter(
            sync_mode__in=[
                CourseRunSyncMode.SYNC_TO_DRAFT,
                CourseRunSyncMode.SYNC_TO_PUBLIC,
            ]
        ):
            course_runs_to_update = CourseRun.objects.filter(
                Q(pk=course_run.pk)
                | Q(
                    draft_course_run__sync_mode=CourseRunSyncMode.SYNC_TO_PUBLIC,
                    draft_course_run=course_run,
                )
            )
            # NAU: only write when something changed
            changed_fields = get_changed_fields(course_runs_to_update, validated_data)
            if changed_fields:
                nb_updated = course_runs_to_update.update(**validated_data)
            else:
                nb_updated = course_runs_to_update.count()

            public_course = course_run.direct_course.public_extension
            if course_run.sync_mode == CourseRunSyncMode.SYNC_TO_PUBLIC:
                if public_course:
                    # If the public course run did not exist yet it has to be created
                    public_course_run_created = nb_updated == 1
                    if public_course_run_created:
                        public_course.copy_relations(course_run.direct_course)

                    # NAU: nothing to do if the submitted data did not change anything
                    if not (public_course_run_created or changed_fields):
                        continue

                    # NAU: the enrollment count is not indexed, so when it is the only field
                    # that changed the course does not have to be reindexed and the search
                    # cache (catalog) is still valid.
                    reindex = public_course_run_created or bool(
                        changed_fields - {"enrollment_count"}
                    )
                    if reindex:
                        # What we did has changed the public course page. We must reindex it
                        cms_signals.post_publish.send(
                            sender=Page,
                            instance=course_run.direct_course.extended_object,
                            language=None,
                        )
                    # We also need to clear the cache of the public course page
                    # and the search index (catalog). NAU: the cache of the course pages can
                    # only be invalidated for the whole site, so the setting allows to keep
                    # it when the only change is the enrollment count.
                    if reindex or getattr(
                        settings,
                        "RICHIE_COURSE_RUN_SYNC_CLEAR_PAGE_CACHE_ON_ENROLLMENT_COUNT_CHANGE",
                        True,
                    ):
                        course_run.direct_course.extended_object.clear_cache()
                    if reindex:
                        caches["search"].clear()
            else:
                course_run.refresh_from_db()
                course_run.mark_course_dirty()
        return

    # We need to create a new course run
    if lms.default_course_run_sync_mode == CourseRunSyncMode.MANUAL:
        raise ValidationError(
            {"resource_link": ["Unknown course run when creation is deactivated."]}
        )

    # Look for the course targeted by the resource link
    course_code = normalize_code(lms.extract_course_code(data))
    try:
        course = Course.objects.distinct().get(
            code=course_code,
            extended_object__publisher_is_draft=True,
            # Exclude snapshots
            extended_object__node__parent__cms_pages__course__isnull=True,
        )
    except Course.DoesNotExist as exc:
        # Create the course page in draft
        raise ValidationError(
            {"resource_link": [f"Unknown course: {course_code:s}."]}
        ) from exc

    # Instantiate a new draft course run
    draft_course_run = CourseRun(
        direct_course=course, sync_mode=sync_mode, **validated_data
    )

    # Create the related public course run if necessary
    if sync_mode == CourseRunSyncMode.SYNC_TO_PUBLIC:
        # Don't mark the related course page dirty and directly add
        # the course run to the corresponding public course page
        draft_course_run.save()
        if course.public_extension_id:
            public_course_run = CourseRun(
                direct_course=course.public_extension,
                draft_course_run=draft_course_run,
                sync_mode=sync_mode,
                **validated_data,
            )
            public_course_run.save()

            # What we did has changed the public course page. We must reindex it
            cms_signals.post_publish.send(
                sender=Page, instance=course.extended_object, language=None
            )
            # We also need to clear the cache of the public course page
            # and the search index (catalog)
            course.extended_object.clear_cache()
            caches["search"].clear()
    else:
        # Save the draft course run marking the course page dirty
        draft_course_run.save()
        draft_course_run.mark_course_dirty()


def apply():
    """Replace the function called by the synchronization endpoint. Idempotent."""
    api.sync_course_run = sync_course_run
