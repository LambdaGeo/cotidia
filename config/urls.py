from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    # Endereço do admin por variável (AT_ADMIN_CAMINHO; ADR 0117).
    path(f"{settings.ADMIN_CAMINHO}/", admin.site.urls),
    path("", include("tracker.urls")),
]
if settings.RECURSOS["login"]:
    # O /admin entra pela mesma tela de login, com o mesmo limite de tentativas (ADR 0098).
    urlpatterns.insert(0, path(
        f"{settings.ADMIN_CAMINHO}/login/",
        RedirectView.as_view(pattern_name="entrar", query_string=True),
        name="admin-login-pelo-entrar",
    ))

# Páginas de erro em português, sem depender do login (revisão antes de congelar).
handler404 = "tracker.erros.nao_encontrado"
handler403 = "tracker.erros.sem_acesso"
