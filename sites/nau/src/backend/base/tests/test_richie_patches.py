"""Test the NAU patches on top of Richie."""

from datetime import timedelta
from importlib.metadata import version
from unittest import mock

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from cms.test_utils.testcases import CMSTestCase
from richie.apps.courses.factories import CourseFactory, CourseRunFactory
from richie.apps.courses.models import Course

from base import richie_patches
from base.richie_patches import best_course_run, course_run_sync


@override_settings(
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
class RichiePatchesTestCase(CMSTestCase):
    """The patches only apply to the Richie version they were written for."""

    def test_supported_richie_version(self):
        """Fails when Richie is upgraded, to review (drop or port) the patches."""
        self.assertEqual(version("richie"), richie_patches.SUPPORTED_RICHIE_VERSION)

    def test_apply_skips_unsupported_richie_version(self):
        """On another Richie version the upstream behaviour is kept."""
        with mock.patch.object(
            richie_patches, "version", return_value="99.0.0"
        ), mock.patch.object(
            best_course_run, "apply"
        ) as mock_best_course_run, mock.patch.object(
            course_run_sync, "apply"
        ) as mock_course_run_sync:
            self.assertFalse(richie_patches.apply())
        mock_best_course_run.assert_not_called()
        mock_course_run_sync.assert_not_called()

    def test_apply_is_idempotent(self):
        """Applying the patches again does not wrap the property twice."""
        patched = Course.best_course_run
        self.assertTrue(patched.fget.nau_memoized)
        self.assertTrue(richie_patches.apply())
        self.assertIs(Course.best_course_run, patched)

    def test_best_course_run_is_computed_once_per_course(self):
        """The properties relying on the best course run share a single computation."""
        course = CourseFactory()
        now = timezone.now()
        CourseRunFactory(
            direct_course=course,
            start=now - timedelta(days=400),
            end=now - timedelta(days=300),
            enrollment_start=now - timedelta(days=500),
            enrollment_end=now - timedelta(days=350),
        )
        ongoing_open = CourseRunFactory(
            direct_course=course,
            start=now - timedelta(days=10),
            end=now + timedelta(days=100),
            enrollment_start=now - timedelta(days=30),
            enrollment_end=now + timedelta(days=50),
        )

        first_course = Course.objects.get(pk=course.pk)
        with CaptureQueriesContext(connection) as single:
            self.assertEqual(first_course.best_course_run.pk, ongoing_open.pk)

        fresh_course = Course.objects.get(pk=course.pk)
        with self.assertNumQueries(len(single)):
            self.assertEqual(fresh_course.best_course_run.pk, ongoing_open.pk)
            self.assertIsNotNone(fresh_course.state)
            self.assertIs(fresh_course.best_course_run, fresh_course.best_course_run)

        # Each instance has its own result
        other_course = Course.objects.get(pk=course.pk)
        self.assertIsNot(other_course.best_course_run, fresh_course.best_course_run)

    def test_best_course_run_without_course_run(self):
        """A course without course runs has no best course run, as before."""
        course = Course.objects.get(pk=CourseFactory().pk)
        self.assertIsNone(course.best_course_run)
        self.assertIsNone(course.best_course_run)
