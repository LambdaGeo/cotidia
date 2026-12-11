from django.conf import settings

from .estudo import cronometro_ativo
from .models import Status


def cronometro(request):
    """Disponibiliza o cronômetro em andamento para a barra do topo de todas as páginas."""
    base = {"opcoes_status": Status.choices}
    if request.user.is_authenticated:
        base["cronometro"] = cronometro_ativo(request.user)
    return base


def recursos(request):
    """O que está ligado neste modo (ADR 0022): os templates escondem o resto."""
    dados = {"recursos": settings.RECURSOS}
    if settings.RECURSOS.get("avisos"):  # chave pública dos avisos por push (ADR 0093)
        dados["vapid_publica"] = settings.VAPID_PUBLICA
    return dados


def indicacoes(request):
    """Quantas indicações de amigos esperam resposta (ADR 0111), para o selo em Amigos.
    A contagem só roda se a página usar o valor."""
    if not (settings.RECURSOS.get("social") and request.user.is_authenticated):
        return {}
    from functools import cache

    from .indicacoes import n_novas

    return {"n_indicacoes": cache(lambda: n_novas(request.user))}
