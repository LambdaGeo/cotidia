from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("tracker.urls")),
]
if settings.RECURSOS["login"]:
    # O /admin entra pela mesma tela de login, com o mesmo limite de tentativas (ADR 0098).
    urlpatterns.insert(0, path(
        "admin/login/",
        RedirectView.as_view(pattern_name="entrar", query_string=True),
        name="admin-login-pelo-entrar",
    ))
