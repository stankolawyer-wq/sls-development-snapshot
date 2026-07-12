from django.apps import AppConfig


class SlsAiCoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "sls_ai_core"
    verbose_name = "SLS AI Core"

    def ready(self) -> None:
        # Import registries once Django is ready.
        from .instructions.registry import instruction_registry
        from .tools.registry import tool_registry

        instruction_registry.autodiscover_defaults()
        tool_registry.autodiscover_defaults()
