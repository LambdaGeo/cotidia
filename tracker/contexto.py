from django.conf import settings

from .estudo import cronometro_ativo
from .models import Status


def cronometro(request):
    """Disponibiliza o cronômetro em andamento para a barra do topo de todas as páginas."""
    base = {"opcoes_status": Status.choices}
    if request.user.is_authenticated:
        base["cronometro"] = cronometro_ativo(request.user)
    return base


def revisao(request):
    """A "Revisão de cartões" da pessoa (ADR 0131), para a Biblioteca escrever "Prática do
    Cotidia" no lugar do tipo. Só consulta se a página usar o valor."""
    if not request.user.is_authenticated:
        return {}
    from functools import cache

    from .models import Perfil

    @cache
    def revisao_id():
        return (
            Perfil.objects.filter(usuario=request.user)
            .values_list("registro_revisao_id", flat=True)
            .first()
        )

    return {"revisao_id": revisao_id}


def recursos(request):
    """O que está ligado neste modo (ADR 0022): os templates escondem o resto."""
    dados = {"recursos": settings.RECURSOS}
    if settings.RECURSOS.get("avisos"):  # chave pública dos avisos por push (ADR 0093)
        dados["vapid_publica"] = settings.VAPID_PUBLICA
    return dados


def indicacoes(request):
    """Indicações para responder e retornos não vistos (ADRs 0111 e 0112): o selo em Amigos.
    A contagem só roda se a página usar o valor."""
    if not (settings.RECURSOS.get("social") and request.user.is_authenticated):
        return {}
    from functools import cache

    from .indicacoes import n_selo

    return {"n_indicacoes": cache(lambda: n_selo(request.user))}


def termo(request):
    """Termo de participação (ADR 0120): link no rodapé e aviso de encerramento da turma."""
    if not settings.RECURSOS.get("termo"):
        return {}
    from . import termo as t

    dados = {"termo_contato": settings.TERMO.get("contato", "")}
    if request.user.is_authenticated:
        dados["aviso_encerramento"] = t.aviso_encerramento()
    return dados
