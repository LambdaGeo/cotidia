from django.conf import settings

from .estudo import cronometro_ativo
from .models import Situacao, Status


def cronometro(request):
    """Disponibiliza o cronômetro em andamento para a barra do topo de todas as páginas."""
    base = {"opcoes_status": Status.choices, "opcoes_situacao": Situacao.choices}
    if request.user.is_authenticated:
        base["cronometro"] = cronometro_ativo(request.user)
    return base


def recursos(request):
    """O que está ligado neste modo (ADR 0022): os templates escondem o resto."""
    return {"recursos": settings.RECURSOS}
