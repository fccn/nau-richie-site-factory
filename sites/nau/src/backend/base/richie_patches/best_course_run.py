"""
Compute the best course run of a course once per course instance.

`Course.best_course_run` runs a query on every access, and `state`, `offer`, `price`,
`certificate_offer`... call it again, so rendering a course glimpse evaluated it about 20
times. Rendering a programme page with 24 courses in production ran 2,168 queries, 696
of them on the course run table; memoized, 1,424 and 96.

The result is kept on the instance, which is loaded for one request (or one item
when indexing). Code that keeps a course instance alive while changing its course
runs would see the previous result.
"""

from richie.apps.courses.models import Course

CACHE_ATTRIBUTE = "_nau_best_course_run"


# pylint: disable-next=line-too-long
# Raincoat: pypi package: richie==3.5.1 path: richie/apps/courses/models/course.py element: Course.best_course_run  # noqa
def apply():
    """Replace the `best_course_run` property of `Course`. Idempotent."""
    original = Course.best_course_run
    if getattr(original.fget, "nau_memoized", False):
        return

    def best_course_run(self):
        if CACHE_ATTRIBUTE not in self.__dict__:
            self.__dict__[CACHE_ATTRIBUTE] = original.fget(self)
        return self.__dict__[CACHE_ATTRIBUTE]

    best_course_run.nau_memoized = True
    Course.best_course_run = property(best_course_run, doc=original.__doc__)
