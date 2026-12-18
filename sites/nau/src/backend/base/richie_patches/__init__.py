"""
NAU patches on top of Richie.

Each module of this package backports a change that is not in the Richie version we
run. Keep them small and self-contained so that they can be dropped, or replaced by
the upstream change, when Richie is upgraded.

They are applied only on the Richie version they were written and tested against:
on any other version we fall back to the upstream behaviour, and the test
`test_supported_richie_version` fails to remind to review them (drop the ones that are
released upstream, port the others and bump `SUPPORTED_RICHIE_VERSION`).
"""

import logging
from importlib.metadata import version

from . import best_course_run, course_run_sync

logger = logging.getLogger(__name__)

SUPPORTED_RICHIE_VERSION = "3.5.1"


def apply():
    """Apply the patches. Return whether they were applied."""
    installed_version = version("richie")
    if installed_version != SUPPORTED_RICHIE_VERSION:
        logger.warning(
            "NAU patches not applied: they were written for Richie %s and %s is installed",
            SUPPORTED_RICHIE_VERSION,
            installed_version,
        )
        return False

    best_course_run.apply()
    course_run_sync.apply()
    return True
