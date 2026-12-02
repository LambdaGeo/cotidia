"""Páginas dos cartões (ADR 0027)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import content_disposition_header, url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import cartoes, servicos
from .forms import CartaoForm


def _voltar(request, padrao: str):
    destino = request.POST.get("next") or request.GET.get("next") or ""
    if url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()},
                                       require_https=request.is_secure()):
        return redirect(destino)
    return redirect(padrao)


POR_PAGINA = 50


def _filtros(request):
    try:
        registro_id = int(request.GET.get("item") or 0) or None
    except ValueError:
        registro_id = None
    return request.GET.get("q", ""), registro_id, request.GET.get("topico", "")


@login_required
def lista(request):
    form = CartaoForm(request.POST or None, usuario=request.user,
                      initial={"registro": request.GET.get("item") or None})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            r = cartoes.guardar(request.user, d["frente"], d["verso"], d["exemplo"],
                                registro_id=d["registro"], referencia=d["referencia"],
                                topicos=servicos.topicos_de_texto(d["topicos_texto"]))
        except servicos.NaoEncontrado:
            raise Http404 from None
        except servicos.Invalido as e:
            form.add_error("frente", str(e))
        else:
            if r.criado:
                messages.success(request, f"Cartão “{r.cartao.frente}” guardado.")
            else:
                messages.info(request, f"Você já tinha um cartão “{r.cartao.frente}”.")
            return _voltar(request, reverse("cartoes"))
    texto, registro_id, topico = _filtros(request)
    todos = cartoes.listar(request.user)
    filtrados = cartoes.listar(request.user, texto, registro_id, topico)
    try:
        limite = max(POR_PAGINA, int(request.GET.get("n") or POR_PAGINA))
    except ValueError:
        limite = POR_PAGINA
    n_filtrados = filtrados.count()
    mais = request.GET.copy()
    mais["n"] = limite + POR_PAGINA
    return render(request, "tracker/cartoes.html", {
        "form": form,
        "cartoes": list(filtrados[:limite]),
        "n_filtrados": n_filtrados,
        "mostrando": min(limite, n_filtrados),
        "url_mais": mais.urlencode() if n_filtrados > limite else "",
        "rodada": min(cartoes.RODADA, n_filtrados),
        "total": todos.count(),
        "texto": texto, "item_atual": registro_id, "topico_atual": topico,
        "itens": (request.user.registros.filter(cartoes__isnull=False).distinct()
                  .select_related("item").order_by("item__titulo")),
        "topicos": sorted({t.nome for c in todos for t in c.topicos.all()}),
        "filtrado": bool(texto or registro_id or topico),
    })


@login_required
def editar(request, cartao_id):
    try:
        c = cartoes.meu_cartao(request.user, cartao_id)
    except servicos.NaoEncontrado:
        raise Http404 from None
    form = CartaoForm(request.POST or None, usuario=request.user, initial={
        "frente": c.frente, "verso": c.verso, "exemplo": c.exemplo,
        "registro": c.registro_id, "referencia": c.referencia,
        "topicos_texto": ", ".join(t.nome for t in c.topicos.all())})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            cartoes.editar(request.user, c.id, frente=d["frente"], verso=d["verso"],
                           exemplo=d["exemplo"], registro_id=d["registro"],
                           referencia=d["referencia"],
                           topicos=servicos.topicos_de_texto(d["topicos_texto"]))
        except servicos.Invalido as e:
            form.add_error("frente", str(e))
        else:
            messages.success(request, "Cartão salvo.")
            return redirect("cartoes")
    return render(request, "tracker/editar_cartao.html", {"form": form, "cartao": c})


@login_required
@require_POST
def remover(request, cartao_id):
    try:
        cartoes.remover(request.user, cartao_id)
    except servicos.NaoEncontrado:
        raise Http404 from None
    messages.success(request, "Cartão removido.")
    return _voltar(request, reverse("cartoes"))


@login_required
def anki(request):
    texto, registro_id, topico = _filtros(request)
    conteudo = cartoes.para_anki(cartoes.listar(request.user, texto, registro_id, topico))
    resposta = HttpResponse(conteudo, content_type="text/plain; charset=utf-8")
    resposta["Content-Disposition"] = content_disposition_header(True, "cartoes-anki.txt")
    return resposta


@login_required
def revisar(request):
    """Modo de estudo: um cartão por vez, frente e verso (ADR 0027), em rodadas de 20,
    primeiro os nunca revisados e depois os vistos há mais tempo. Só se grava quando
    cada cartão foi revisado; a repetição espaçada de verdade continua no Anki."""
    texto, registro_id, topico = _filtros(request)
    lista = [
        {"id": c.id, "frente": c.frente, "verso": c.verso, "exemplo": c.exemplo,
         "origem": " · ".join(x for x in (c.registro.item.titulo if c.registro else "",
                                           c.referencia) if x)}
        for c in cartoes.para_revisar(request.user, texto, registro_id, topico)
    ]
    filtro = request.GET.copy()
    filtro.pop("n", None)
    return render(request, "tracker/revisar_cartoes.html", {
        "cartoes_json": lista, "total": len(lista),
        "no_filtro": cartoes.listar(request.user, texto, registro_id, topico).count(),
        "filtro": filtro.urlencode(),
    })


@login_required
@require_POST
def revisados(request):
    """Recebe os ids dos cartões que acabaram de ser revisados (um ou mais)."""
    from django.http import JsonResponse

    n = cartoes.marcar_revisados(request.user, request.POST.getlist("id"))
    return JsonResponse({"marcados": n})
