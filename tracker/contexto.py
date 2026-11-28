from .estudo import cronometro_ativo
from .models import Situacao, Status


def cronometro(request):
    """Disponibiliza o cronômetro em andamento para a barra do topo de todas as páginas."""
    base = {"opcoes_status": Status.choices, "opcoes_situacao": Situacao.choices}
    if request.user.is_authenticated:
        base["cronometro"] = cronometro_ativo(request.user)
    return base
