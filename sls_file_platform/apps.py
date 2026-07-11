from django.apps import AppConfig


class SlsFilePlatformConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "sls_file_platform"
    verbose_name = "SLS Universal File Platform"

    def ready(self):
        from . import signals  # noqa: F401
