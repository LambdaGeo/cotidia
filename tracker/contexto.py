from .estudo import cronometro_ativo


def cronometro(request):
    """Disponibiliza o cronômetro em andamento para a barra do topo de todas as páginas."""
    if request.user.is_authenticated:
        return {"cronometro": cronometro_ativo(request.user)}
    return {}
