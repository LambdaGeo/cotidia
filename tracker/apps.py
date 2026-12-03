from django.apps import AppConfig
from django.conf import settings


class TrackerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "tracker"
    verbose_name = "Cotidia"

    def ready(self) -> None:
        if settings.RECURSOS.get("desktop"):
            from . import desktop

            desktop.conectar_sinais()
