from django.apps import AppConfig
from django.conf import settings


class TrackerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "tracker"
    verbose_name = "Cotidia"

    def ready(self) -> None:
        from django.db.models.signals import post_migrate

        # termo registra a conferência do AT_TERMO_ARQUIVO (adendo da ADR 0120).
        from . import papeis, termo  # noqa: F401

        # Papéis (ADR 0096): os grupos existem em todo banco, depois de cada migrate.
        post_migrate.connect(papeis.garantir_grupos, sender=self)
        if settings.RECURSOS.get("desktop"):
            from . import desktop

            desktop.conectar_sinais()
