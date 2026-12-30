"""Acompanhamento pessoal de produções, separado do estado de estudo."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST, require_safe

from . import producoes, servicos
from .models import EtapaProducao, Registro


@login_required
@require_safe
def lista(request):
    etapa_atual = request.GET.get("etapa", "")
    texto = request.GET.get("q", "").strip()[:200]
    if etapa_atual not in EtapaProducao.values:
        etapa_atual = ""
    qs = Registro.objects.filter(usuario=request.user, producao=True, arquivado=False)
    if texto:
        qs = qs.filter(Q(item__titulo__icontains=texto) | Q(notas__icontains=texto))
    contagens = dict(qs.values("etapa_producao").annotate(n=Count("id"))
                     .values_list("etapa_producao", "n"))
    if etapa_atual:
        qs = qs.filter(etapa_producao=etapa_atual)
    pagina = Paginator(qs.select_related("item").order_by("-atualizado_em", "-pk"), 20)
    nome = servicos.perfil_de(request.user).nome_autor_producao
    sugestoes = Paginator(
        producoes.sugeridas(request.user, nome).select_related("item")
        .order_by("-atualizado_em", "-pk"), 20).get_page(request.GET.get("sugestoes"))
    return render(request, "tracker/producoes.html", {
        "nome_autor": nome, "sugestoes": sugestoes,
        "pagina": pagina.get_page(request.GET.get("page")),
        "etapas": EtapaProducao.choices,
        "filtros": [(v, r, contagens.get(v, 0)) for v, r in EtapaProducao.choices],
        "total": sum(contagens.values()), "etapa_atual": etapa_atual, "texto": texto,
    })


@login_required
@require_POST
def nome_autor(request):
    try:
        producoes.definir_nome(request.user, request.POST.get("nome", ""))
    except servicos.Invalido as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Nome para sugestões atualizado.")
    return redirect("producoes")


@login_required
@require_POST
def confirmar(request):
    # O formulário pagina de 20 em 20; limites também valem para POST manual.
    valores = request.POST.getlist("registro")
    if len(valores) > 20 or any(
            not v.isascii() or not v.isdigit() or len(v) > 18 for v in valores):
        messages.error(request, "Seleção inválida.")
    else:
        n = producoes.confirmar(request.user, [int(v) for v in valores])
        messages.success(request, f"{n} produções adicionadas.")
    return redirect("producoes")


@login_required
@require_POST
def etapa(request, registro_id):
    try:
        servicos.definir_etapa_producao(request.user, registro_id, request.POST.get("etapa", ""))
    except servicos.NaoEncontrado as exc:
        raise Http404 from exc
    except servicos.Invalido as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Etapa atualizada.")
    return redirect("producoes")
