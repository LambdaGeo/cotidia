"""Caderno (ADR 0061): o que você aprendeu. Diário (as anotações das sessões, de todos os
itens) e Cartões, numa aba só. O tempo fica no Progresso."""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.http import content_disposition_header

from . import cartoes, diario

PERIODOS = {"30": 30, "90": 90, "365": 365}


def _entradas(request):
    periodo = request.GET.get("periodo", "")
    desde = None
    if periodo in PERIODOS:
        desde = timezone.localdate() - timedelta(days=PERIODOS[periodo] - 1)
    item = request.GET.get("item", "")
    registro_id = int(item) if item.isdigit() else None
    return diario.do_usuario(request.user, desde, registro_id), periodo, registro_id


@login_required
def diario_geral(request):
    entradas, periodo, registro_id = _entradas(request)
    filtro = diario.TIPOS.get(request.GET.get("ver", ""))
    contexto = {
        "entradas": entradas, "filtro": filtro, "periodo": periodo,
        "contagem": diario.contagem(entradas), "rotulos": diario.ROTULOS,
        "para_hoje": cartoes.para_hoje(request.user).count(),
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
    entradas, _, _ = _entradas(request)
    resposta = HttpResponse(diario.markdown_geral(request.user, entradas),
                            content_type="text/markdown; charset=utf-8")
    resposta["Content-Disposition"] = content_disposition_header(True, "diario.md")
    return resposta
