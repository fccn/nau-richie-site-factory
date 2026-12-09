"""
API routes exposed by our base app.
"""

from django.urls import re_path

from .views import redirect_edx_resources

# Support course OpenEdX routes, like the about, course, course mode choose and studio url.
# https://www.ap.nau.edu.pt/courses/course-v1:acme+00001+session01/about
# https://www.ap.nau.edu.pt/courses/course-v1:acme+00001+session01/course/
# https://www.ap.nau.edu.pt/course_modes/choose/course-v1:acme+00001+session01
# https://www.ap.nau.edu.pt/settings/details/course-v1:acme+00001+session01
# Each key part can't span "/" or "+", so matching can't backtrack across them.
# The session can be empty: GEADAP links to "/redirect/course-v1:ORG+CODE+/" so
# that the link keeps working for every new course run.
COURSE_KEY_PATTERN = (
    r"(course-v1:)(?P<organization>[^/+]+)"
    r"(\+)(?P<course>[^/+]+)"
    r"(\+)(?P<session>[^/+]*)"
)

# http://open-fun.fr/universities/acme/
ORGANIZATION_KEY_PATTERN = r"(?P<organization>[^\/]*)"

urlpatterns = [
    re_path(
        # "^" stops Django's re.search() from retrying ".*/" at every offset.
        rf"^.*/{COURSE_KEY_PATTERN}",
        redirect_edx_resources,
        name="redirect_edx_courses",
    ),
    re_path(
        rf"redirects/partners/{ORGANIZATION_KEY_PATTERN}/?$",
        redirect_edx_resources,
        name="redirect_edx_courses",
    ),
]
