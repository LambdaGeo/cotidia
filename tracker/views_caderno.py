"""Caderno (ADR 0061): o que você aprendeu. Diário (as anotações das sessões, de todos os
itens) e Cartões, numa aba só. O tempo fica no Progresso."""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.http import content_disposition_header

from . import cartoes, diario
from .offline import guardar_offline

PERIODOS = {"30": 30, "90": 90, "365": 365}
# Sem período na URL, o Caderno abre nos últimos 3 meses: com anos de uso, "tudo" vira
# milhares de anotações numa página só (ADR 0097). "tudo" continua a um toque.
PADRAO = "90"


def _desde(periodo):
    if periodo in PERIODOS:
        return timezone.localdate() - timedelta(days=PERIODOS[periodo] - 1)
    return None


def _entradas(request, padrao=PADRAO):
    item = request.GET.get("item", "")
    registro_id = int(item) if item.isdigit() else None
    # Um item só tem poucas anotações: aí o padrão é ver tudo.
    periodo = request.GET.get("periodo")
    if periodo is None:
        periodo = "tudo" if registro_id else padrao
    elif periodo not in PERIODOS:
        periodo = "tudo"  # inclui o "?periodo=" dos links antigos
    entradas = diario.do_usuario(request.user, _desde(periodo), registro_id)
    if not entradas and "periodo" not in request.GET and periodo in PERIODOS:
        # Nada nos últimos meses: mostra as antigas em vez de uma página vazia.
        periodo = "tudo"
        entradas = diario.do_usuario(request.user, None, registro_id)
    return entradas, periodo, registro_id


@login_required
@guardar_offline
def diario_geral(request):
    entradas, periodo, registro_id = _entradas(request)
    filtro = diario.TIPOS.get(request.GET.get("ver", ""))
    contexto = {
        "entradas": entradas, "filtro": filtro, "periodo": periodo,
        "contagem": diario.contagem(entradas), "rotulos": diario.ROTULOS,
        "para_hoje": cartoes.para_hoje(request.user).count(),
        "periodos": [("90", "3 meses"), ("365", "1 ano"), ("tudo", "Tudo")],
        "item_filtro": next((e.sessao.registro for e in entradas), None) if registro_id else None,
        "aba": "diario",
        "hoje": timezone.localdate(),
    }
    if filtro:
        contexto["blocos"] = [(e.sessao, b) for e in entradas for b in e.blocos
                              if b.tipo == filtro]
    else:
        dias: dict = {}
        for e in entradas:
            dias.setdefault(e.sessao.data, []).append(e)
        contexto["dias"] = list(dias.items())
    return render(request, "tracker/caderno.html", contexto)


@login_required
def diario_geral_md(request):
    entradas, _, _ = _entradas(request, padrao="tudo")
    resposta = HttpResponse(diario.markdown_geral(request.user, entradas),
                            content_type="text/markdown; charset=utf-8")
    resposta["Content-Disposition"] = content_disposition_header(True, "diario.md")
    return resposta
