"""Recursos ligados ou desligados conforme o modo (ADR 0022).

O código pergunta "tem social?", nunca "é desktop?": assim o modo fica num lugar só
(config/settings.py) e um recurso pode mudar de modo sem caçar ifs pelo código."""

from functools import wraps

from django.conf import settings
from django.http import Http404


def ligado(nome: str) -> bool:
    return bool(settings.RECURSOS.get(nome, False))


def requer_recurso(nome: str):
    """Views de um recurso desligado respondem 404, como se não existissem."""

    def decorador(view):
        @wraps(view)
        def envolvida(request, *args, **kwargs):
            if not ligado(nome):
                raise Http404
            return view(request, *args, **kwargs)

        return envolvida

    return decorador


def vitrine(view):
    """Páginas do catálogo abertas a visitantes (ADR 0119), a não ser com AT_VITRINE=0.

    Fechada, quem não entrou vai para a tela de entrar e volta à página depois (ADR 0122)."""

    @wraps(view)
    def envolvida(request, *args, **kwargs):
        if not ligado("vitrine") and not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login

            return redirect_to_login(request.get_full_path())
        return view(request, *args, **kwargs)

    return envolvida
