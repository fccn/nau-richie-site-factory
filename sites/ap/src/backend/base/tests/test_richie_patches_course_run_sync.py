"""Test the NAU patch of the course run synchronization."""

from unittest import mock

from django.conf import settings
from django.core.cache import caches
from django.test import override_settings
from django.utils.translation import gettext_lazy as _

from cms.models import Page
from cms.signals import post_publish
from cms.test_utils.testcases import CMSTestCase
from richie.apps.courses import api
from richie.apps.courses.factories import CourseFactory, CourseRunFactory
from richie.apps.courses.models import Course, CourseRun
from richie.apps.courses.serializers import SyncCourseRunSerializer
from richie.apps.courses.utils import get_signature

from base.richie_patches import course_run_sync


@mock.patch.object(post_publish, "send", wraps=post_publish.send)
@override_settings(
    RICHIE_COURSE_RUN_SYNC_SECRETS=["shared secret"],
    RICHIE_DEFAULT_COURSE_RUN_SYNC_MODE="sync_to_public",
    RICHIE_LMS_BACKENDS=[
        {
            "BASE_URL": "http://localhost:8073",
            "BACKEND": "richie.apps.courses.lms.edx.EdXLMSBackend",
            "COURSE_RUN_SYNC_NO_UPDATE_FIELDS": [],
            "COURSE_REGEX": r"^.*/courses/(?P<course_id>.*)/course/?$",
            "JS_BACKEND": "dummy",
            "JS_COURSE_REGEX": r"^.*/courses/(?<course_id>.*)/course/?$",
        }
    ],
    TIME_ZONE="UTC",
    RFC_5646_LOCALES=["en-US", "pt-PT"],
    LANGUAGE_CODE="en",
    LANGUAGES=(("en", _("English Lang")), ("pt", _("Portuguese Lang"))),
    CMS_LANGUAGES={
        "default": {
            "public": True,
            "hide_untranslated": False,
            "redirect_on_fallback": True,
            "fallbacks": ["en", "pt"],
        },
        1: [
            {
                "public": True,
                "code": "en",
                "hide_untranslated": False,
                "name": _("English Lang"),
                "fallbacks": ["pt"],
                "redirect_on_fallback": False,
            },
            {
                "public": True,
                "code": "pt",
                "hide_untranslated": False,
                "name": _("Portuguese Lang"),
                "fallbacks": ["en"],
                "redirect_on_fallback": False,
            },
        ],
    },
)
class CourseRunSyncPatchTestCase(CMSTestCase):
    """The synchronization only clears the caches when something changed."""

    maxDiff = None

    def authorize(self, data):
        """Build the authorization header for the request."""
        return get_signature(
            # pylint: disable=protected-access
            self.client._encode_json(data, "application/json"),
            settings.RICHIE_COURSE_RUN_SYNC_SECRETS[0],
        )

    def post_sync(self, data):
        """Post the data and return the mocks of the page cache and search cache clearing."""
        with (
            mock.patch.object(caches["search"], "clear") as mock_search_clear,
            mock.patch.object(Page, "clear_cache") as mock_page_clear,
        ):
            response = self.client.post(
                "/api/v1.0/course-runs-sync",
                data,
                content_type="application/json",
                HTTP_AUTHORIZATION=self.authorize(data),
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"success": True})
        return mock_page_clear, mock_search_clear

    def create_synced_published_course(self, mock_signal):
        """
        Create a published course with a course run in "sync_to_public" mode that was
        already synchronized once. Return the course and the data that were synchronized.
        """
        link = "http://example.edx:8073/courses/course-v1:edX+DemoX+01/course/"
        course = CourseFactory(code="DemoX")
        CourseRunFactory(
            direct_course=course, resource_link=link, sync_mode="sync_to_public"
        )
        course.extended_object.publish("en")
        course.refresh_from_db()

        data = {
            "resource_link": link,
            "start": "2020-12-09T09:31:59.417817Z",
            "end": "2021-03-14T09:31:59.417895Z",
            "enrollment_start": "2020-11-09T09:31:59.417936Z",
            "enrollment_end": "2020-12-24T09:31:59.417972Z",
            "languages": ["en", "fr"],
            "enrollment_count": 15682,
            "catalog_visibility": "course_and_search",
            "price": "59.99",
            "price_currency": "EUR",
            "offer": "paid",
            "certificate_price": "19.99",
            "certificate_offer": "paid",
            "discounted_price": "53.99",
            "discount": "-10%",
            "certificate_discounted_price": "27.98",
            "certificate_discount": "-30%",
        }
        self.post_sync(data)
        mock_signal.reset_mock()
        return course, data

    def assert_course_runs_synced(self, course, data):
        """Check that the draft and the public course runs hold the submitted data."""
        self.assertEqual(CourseRun.objects.count(), 2)
        draft_course_run = CourseRun.objects.get(direct_course=course)
        self.assertEqual(SyncCourseRunSerializer(instance=draft_course_run).data, data)
        public_course_run = CourseRun.objects.get(direct_course=course.public_extension)
        self.assertEqual(SyncCourseRunSerializer(instance=public_course_run).data, data)

    def test_patch_is_applied(self, _mock_signal):
        """The endpoint calls the patched function."""
        self.assertIs(api.sync_course_run, course_run_sync.sync_course_run)

    def test_sync_unchanged(self, mock_signal):
        """Identical data changes nothing: no reindex and no cache cleared."""
        course, data = self.create_synced_published_course(mock_signal)

        mock_page_clear, mock_search_clear = self.post_sync(data)

        self.assert_course_runs_synced(course, data)
        mock_signal.assert_not_called()
        mock_page_clear.assert_not_called()
        mock_search_clear.assert_not_called()

    def test_sync_languages_in_another_order(self, mock_signal):
        """The same languages in another order are not a change."""
        course, data = self.create_synced_published_course(mock_signal)
        data["languages"] = ["fr", "en"]

        mock_page_clear, mock_search_clear = self.post_sync(data)

        mock_signal.assert_not_called()
        mock_page_clear.assert_not_called()
        mock_search_clear.assert_not_called()
        self.assertEqual(
            CourseRun.objects.get(direct_course=course).languages, ["en", "fr"]
        )

    def test_changed_fields_compare_collections_without_type_nor_order(
        self, _mock_signal
    ):
        """Sets, lists and tuples of the same values are equal, whatever their order."""
        course_run = CourseRunFactory(languages=["en", "fr"])
        queryset = CourseRun.objects.filter(pk=course_run.pk)

        for languages in (["fr", "en"], {"en", "fr"}, ("fr", "en")):
            self.assertEqual(
                course_run_sync.get_changed_fields(queryset, {"languages": languages}),
                set(),
            )
        self.assertEqual(
            course_run_sync.get_changed_fields(queryset, {"languages": {"en"}}),
            {"languages"},
        )

    def test_sync_enrollment_count_does_not_publish_the_draft(self, mock_signal):
        """
        Only the enrollment count changed: the unpublished changes of the course stay
        unpublished (in Richie 3.5.1 the post_publish signal copied them to the public page).
        """
        course, data = self.create_synced_published_course(mock_signal)
        course.is_listed = not course.is_listed
        course.save()
        data["enrollment_count"] = 15683

        self.post_sync(data)

        public_course = Course.objects.get(pk=course.public_extension_id)
        self.assertNotEqual(public_course.is_listed, course.is_listed)

    def test_sync_enrollment_count(self, mock_signal):
        """
        Only the enrollment count changed: no reindex, the search cache is kept, and
        the cache of the pages is cleared by default, as before.
        """
        course, data = self.create_synced_published_course(mock_signal)
        data["enrollment_count"] = 15683

        mock_page_clear, mock_search_clear = self.post_sync(data)

        self.assert_course_runs_synced(course, data)
        mock_signal.assert_not_called()
        mock_search_clear.assert_not_called()
        mock_page_clear.assert_called_once()

    @override_settings(
        RICHIE_COURSE_RUN_SYNC_CLEAR_PAGE_CACHE_ON_ENROLLMENT_COUNT_CHANGE=False
    )
    def test_sync_enrollment_count_keeping_page_cache(self, mock_signal):
        """Only the enrollment count changed and the setting keeps the cache of the pages."""
        course, data = self.create_synced_published_course(mock_signal)
        data["enrollment_count"] = 15683

        mock_page_clear, mock_search_clear = self.post_sync(data)

        self.assert_course_runs_synced(course, data)
        mock_signal.assert_not_called()
        mock_search_clear.assert_not_called()
        mock_page_clear.assert_not_called()

    @override_settings(
        RICHIE_COURSE_RUN_SYNC_CLEAR_PAGE_CACHE_ON_ENROLLMENT_COUNT_CHANGE=False
    )
    def test_sync_other_field(self, mock_signal):
        """Any other change reindexes the course and clears every cache."""
        course, data = self.create_synced_published_course(mock_signal)
        data["end"] = "2021-04-14T09:31:59.417895Z"
        data["enrollment_count"] = 15683

        mock_page_clear, mock_search_clear = self.post_sync(data)

        self.assert_course_runs_synced(course, data)
        mock_signal.assert_called_once_with(
            sender=Page, instance=course.extended_object, language=None
        )
        mock_page_clear.assert_called_once()
        mock_search_clear.assert_called_once()
