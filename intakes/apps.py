from django.apps import AppConfig


class IntakesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "intakes"

    def ready(self):
        import intakes.signals