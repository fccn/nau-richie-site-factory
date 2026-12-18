"""Django app configuration of the base app."""

from django.apps import AppConfig


class BaseConfig(AppConfig):
    """Apply the NAU patches on Richie once the apps are loaded."""

    name = "base"

    def ready(self):
        # pylint: disable=import-outside-toplevel
        from . import richie_patches

        richie_patches.apply()
