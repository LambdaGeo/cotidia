"""Acesso ao app desktop (ADR 0022).

O servidor escuta só em 127.0.0.1, mas qualquer programa da máquina alcança esse
endereço, inclusive páginas abertas no navegador. Por isso a janela do app abre com um
segredo gerado a cada execução, que inicia a sessão; sem sessão, a resposta é 403."""

from __future__ import annotations

import getpass
import re
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model, login
from django.http import HttpResponseForbidden
from django.shortcuts import redirect

CAMINHO_ENTRAR = "/desktop/entrar/"

_RECUSA = (
    "<!doctype html><meta charset=utf-8><title>Academic Tracker</title>"
    "<p style='font-family:sans-serif;margin:2rem'>Abra pelo aplicativo Academic Tracker.</p>"
)


def usuario_local():
    """A pessoa dona do app: o primeiro superusuário do banco ou, num banco novo, um
    usuário com o nome de login do sistema, sem senha utilizável."""
    Usuario = get_user_model()
    existente = Usuario.objects.filter(is_superuser=True).order_by("id").first()
    if existente:
        return existente
    try:
        nome = getpass.getuser()
    except Exception:  # noqa: BLE001 - sem usuário no ambiente (contêiner, serviço)
        nome = ""
    nome = re.sub(r"[^\w.@+-]", "", nome)[:150] or "eu"
    u = Usuario(username=nome, is_staff=True, is_superuser=True)
    u.set_unusable_password()
    u.save()
    return u


def _proximo_seguro(valor: str) -> str:
    # Só caminhos internos: nada de "//outro-site" ou "https://...".
    if valor.startswith("/") and not valor.startswith("//") and "\\" not in valor:
        return valor
    return "/"


class AcessoLocal:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == CAMINHO_ENTRAR:
            enviado = request.GET.get("s", "")
            if not secrets.compare_digest(enviado.encode(), settings.SEGREDO_JANELA.encode()):
                return HttpResponseForbidden(_RECUSA)
            login(request, usuario_local(),
                  backend="django.contrib.auth.backends.ModelBackend")
            return redirect(_proximo_seguro(request.GET.get("proximo", "/")))
        if request.path.startswith("/" + settings.STATIC_URL.lstrip("/")):
            return self.get_response(request)
        if not request.user.is_authenticated:
            return HttpResponseForbidden(_RECUSA)
        return self.get_response(request)
