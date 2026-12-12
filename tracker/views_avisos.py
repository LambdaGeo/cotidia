"""Avisos do cronômetro por Web Push (ADR 0093): ligar e desligar por aparelho."""

import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import avisos, servicos
from .recursos import requer_recurso


def _json(request) -> dict:
    try:
        dados = json.loads(request.body or b"{}")
    except ValueError:
        return {}
    return dados if isinstance(dados, dict) else {}


@require_POST
@requer_recurso("avisos")
@login_required
def assinar(request):
    dados = _json(request)
    try:
        avisos.assinar(request.user, dados.get("assinatura") or {}, str(dados.get("aparelho", "")))
    except avisos.AssinaturaInvalida as e:
        return JsonResponse({"erro": str(e)}, status=400)
    return HttpResponse(status=204)


@require_POST
@requer_recurso("avisos")
@login_required
def cancelar(request):
    avisos.cancelar(request.user, str(_json(request).get("endpoint", "")))
    return HttpResponse(status=204)


@require_POST
@requer_recurso("avisos")
@login_required
def testar(request):
    if avisos.testar(request.user):
        messages.success(request, "Aviso de teste enviado. Ele chega em alguns segundos.")
    else:
        messages.error(request, "Nenhum aparelho recebeu o aviso. Desative e ative de novo.")
    return redirect("conta")


@require_POST
@requer_recurso("avisos")
@login_required
def escolhas(request):
    """Que avisos a pessoa quer (ADR 0112): valem para todos os aparelhos dela."""
    perfil = servicos.perfil_de(request.user)
    perfil.avisar_cronometro = request.POST.get("cronometro") == "1"
    if settings.RECURSOS.get("social"):  # sem social, a opção nem aparece
        perfil.avisar_indicacoes = request.POST.get("indicacoes") == "1"
    perfil.save(update_fields=["avisar_cronometro", "avisar_indicacoes"])
    messages.success(request, "Avisos atualizados.")
    return redirect("/conta/#avisos")


@csrf_exempt  # vem do service worker, sem token CSRF; o token assinado faz esse papel
@require_POST
@requer_recurso("avisos")
def acao(request):
    """Botões da notificação fixa (ADR 0094)."""
    dados = _json(request)
    try:
        resposta = avisos.agir_pela_notificacao(str(dados.get("token", "")),
                                                str(dados.get("acao", "")))
    except avisos.TokenInvalido as e:
        return JsonResponse({"erro": str(e)}, status=403)
    return JsonResponse(resposta)
