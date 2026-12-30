"""Páginas dos cartões (ADR 0027)."""

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import content_disposition_header, url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from . import cartoes, offline, revisao, servicos
from .forms import CartaoForm
from .models import Anotacao, EnvioRevisao
from .offline import guardar_offline, login_json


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
    try:
        colecao_id = int(request.GET.get("colecao") or 0) or None
        if colecao_id and not -1 <= colecao_id <= 2**63 - 1:
            colecao_id = None
    except ValueError:
        colecao_id = None
    return request.GET.get("q", ""), registro_id, request.GET.get("topico", ""), colecao_id


@login_required
@guardar_offline
def lista(request):
    form = CartaoForm(request.POST or None, usuario=request.user,
                      initial={"registro": request.GET.get("item") or None,
                               "colecao": request.GET.get("colecao") or None})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            r = cartoes.guardar(request.user, d["frente"], d["verso"], d["exemplo"],
                                registro_id=d["registro"], referencia=d["referencia"],
                                colecao_id=d["colecao"],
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
    texto, registro_id, topico, colecao_id = _filtros(request)
    todos = cartoes.listar(request.user)
    filtrados = cartoes.listar(request.user, texto, registro_id, topico, colecao_id)
    try:
        limite = max(POR_PAGINA, int(request.GET.get("n") or POR_PAGINA))
    except ValueError:
        limite = POR_PAGINA
    n_filtrados = filtrados.count()
    mais = request.GET.copy()
    mais["n"] = limite + POR_PAGINA
    filtrado = bool(texto or registro_id or topico or colecao_id)
    # Sem filtro, a página mostra os grupos (ADR 0049); "ver=todos" mostra a lista corrida.
    por = request.GET.get("por")
    if por not in ("fonte", "topico", "colecao"):
        por = "topico"
    em_grupos = not filtrado and request.GET.get("ver") != "todos"
    if topico == cartoes.SEM_TOPICO:
        rotulo_filtro = "sem tópico"
    elif registro_id == cartoes.SEM:
        rotulo_filtro = "sem fonte"
    elif registro_id:
        r = request.user.registros.filter(id=registro_id).select_related("item").first()
        rotulo_filtro = r.item.titulo if r else ""
    elif colecao_id == cartoes.SEM:
        rotulo_filtro = "sem coleção"
    elif colecao_id:
        c = request.user.colecoes.filter(pk=colecao_id).first()
        rotulo_filtro = c.nome if c else ""
    else:
        rotulo_filtro = topico
    return render(request, "tracker/cartoes.html", {
        "em_grupos": em_grupos,
        "por": por,
        "grupos": cartoes.grupos(request.user, por) if em_grupos else [],
        "rotulo_filtro": rotulo_filtro,
        "form": form,
        "cartoes": list(filtrados[:limite]),
        "n_filtrados": n_filtrados,
        "mostrando": min(limite, n_filtrados),
        "url_mais": mais.urlencode() if n_filtrados > limite else "",
        "para_hoje": cartoes.para_hoje(
            request.user, texto, registro_id, topico, colecao_id).count(),
        "favorito": _favorito(request),
        "total": todos.count(),
        "texto": texto, "item_atual": registro_id, "topico_atual": topico,
        "colecao_atual": colecao_id, "colecoes": request.user.colecoes.order_by("nome"),
        "itens": (request.user.registros.filter(cartoes__isnull=False).distinct()
                  .select_related("item").order_by("item__titulo")),
        "topicos": sorted({t.nome for c in todos for t in c.topicos.all()}),
        "filtrado": filtrado,
    })


@login_required
def editar(request, cartao_id):
    try:
        c = cartoes.meu_cartao(request.user, cartao_id)
    except servicos.NaoEncontrado:
        raise Http404 from None
    form = CartaoForm(request.POST or None, usuario=request.user, initial={
        "frente": c.frente, "verso": c.verso, "exemplo": c.exemplo,
        "registro": c.registro_id, "referencia": c.referencia, "colecao": c.colecao_id,
        "topicos_texto": ", ".join(t.nome for t in c.topicos.all())})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            cartoes.editar(request.user, c.id, frente=d["frente"], verso=d["verso"],
                           exemplo=d["exemplo"], registro_id=d["registro"],
                           referencia=d["referencia"],
                           **({"colecao_id": d["colecao"]} if "colecao" in request.POST else {}),
                           topicos=servicos.topicos_de_texto(d["topicos_texto"]))
        except servicos.NaoEncontrado:
            raise Http404 from None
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


MAX_LOTE = 200


@login_required
@require_POST
def em_lote(request):
    """Ações em vários cartões (ADR 0060): pôr um tópico, ou apagar (com confirmação)."""
    ids = [int(x) for x in request.POST.getlist("r")[:MAX_LOTE] if x.isdigit()]
    voltar = _voltar(request, reverse("cartoes")).url
    acao = request.POST.get("acao")
    if acao == "topico":
        try:
            n = cartoes.por_topico_em_varios(request.user, ids, request.POST.get("valor", ""))
            messages.success(request, f"Tópico posto em {n} cart{'ão' if n == 1 else 'ões'}.")
        except servicos.Invalido as e:
            messages.error(request, str(e))
        return redirect(voltar)
    if acao == "remover":
        lista = list(cartoes.listar(request.user).filter(id__in=ids))
        if not lista:
            return redirect(voltar)
        if request.POST.get("confirmar") == "1":
            for c in lista:
                cartoes.remover(request.user, c.id)
            n = len(lista)
            messages.success(request, f"{n} cart{'ão apagado' if n == 1 else 'ões apagados'}.")
            return redirect(voltar)
        return render(request, "tracker/remover_cartoes.html",
                      {"cartoes": lista, "voltar": voltar})
    return redirect(voltar)


@login_required
def anki(request):
    texto, registro_id, topico, colecao_id = _filtros(request)
    conteudo = cartoes.para_anki(
        cartoes.listar(request.user, texto, registro_id, topico, colecao_id))
    resposta = HttpResponse(conteudo, content_type="text/plain; charset=utf-8")
    resposta["Content-Disposition"] = content_disposition_header(True, "cartoes-anki.txt")
    return resposta


@login_required
@guardar_offline
def revisar(request):
    """Modo de estudo: um cartão por vez, frente e verso (ADR 0027), em rodadas de 20.
    Repetição espaçada simples (caixas de Leitner): entram os que vencem hoje; "sabia"
    empurra o cartão para mais longe, "não sabia" faz ele voltar hoje."""
    texto, registro_id, topico, colecao_id = _filtros(request)
    todos = request.GET.get("todos") == "1"
    lista = [
        {"id": c.id, "frente": cartoes.html(c.frente), "verso": cartoes.html(c.verso),
         "exemplo": cartoes.html(c.exemplo),
         "origem": " · ".join(x for x in (c.registro.item.titulo if c.registro else "",
                                           c.referencia) if x)}
        for c in cartoes.para_revisar(request.user, texto, registro_id, topico, todos=todos,
                                      colecao_id=colecao_id)
    ]
    filtro = request.GET.copy()
    for k in ("n", "todos"):
        filtro.pop(k, None)
    vencem = cartoes.para_hoje(request.user, texto, registro_id, topico, colecao_id)
    proxima = (cartoes.listar(request.user, texto, registro_id, topico, colecao_id)
               .filter(proxima_revisao__isnull=False).order_by("proxima_revisao")
               .values_list("proxima_revisao", flat=True).first())
    # Revisão como hábito (ADR 0131): o tempo da rodada vira sessão da "Revisão de cartões".
    pratica = revisao.registro_da_revisao(request.user)
    contando = revisao.cronometro_contando(request.user)
    return render(request, "tracker/revisar_cartoes.html", {
        "revisao": pratica,
        "revisao_minutos_hoje": revisao.minutos_hoje(request.user),
        "cronometro_contando": contando,
        "cartoes_json": lista, "total": len(lista), "todos": todos,
        "para_hoje": vencem.count(),
        "no_filtro": cartoes.listar(request.user, texto, registro_id, topico, colecao_id).count(),
        "proxima": proxima,
        "filtro": filtro.urlencode(),
    })


@login_json
@require_POST
def responder(request):
    """Resposta a um cartão na revisão: id e sabia=1 ou 0. Vem pela fila do navegador
    (ADR 0133), com a hora da resposta (quando_ms); sem login, 401 em JSON."""
    hora, valida = offline.quando(request)
    if not valida:
        return JsonResponse({"ignorada": True, "motivo": "velha"})
    try:
        c = cartoes.responder(request.user, int(request.POST.get("id") or 0),
                              request.POST.get("sabia") == "1", quando=hora)
    except (ValueError, servicos.NaoEncontrado):
        raise Http404 from None
    return JsonResponse({"caixa": c.caixa, "ignorada": c.ignorada,
                         "proxima": c.proxima_revisao.isoformat() if c.proxima_revisao else None})


# Um envio de tempo chegando com mais atraso que isso foi guardado sem rede: o cronômetro de
# agora não diz nada sobre aquela hora (ADR 0133).
ATRASO_SEM_CONFERIR = timedelta(minutes=10)


@login_json
@require_POST
def tempo_revisao(request):
    """O tempo ativo de uma rodada (segundos), mandado pela tela Revisar (ADR 0131). Pela fila
    (ADR 0133) vem também a hora da rodada (quando_ms) e um identificador do envio (envio),
    para o mesmo tempo nunca contar duas vezes."""
    try:
        segundos = int(request.POST.get("segundos") or 0)
    except ValueError:
        segundos = 0
    agora = timezone.now()
    hora, valida = offline.quando(request, agora)
    chave = (request.POST.get("envio") or "")[:64]
    repetido = bool(chave) and EnvioRevisao.objects.filter(
        usuario=request.user, chave=chave).exists()
    if not valida or repetido:
        res = revisao.Resultado(False, revisao.minutos_hoje(request.user),
                                "repetido" if repetido else "velho",
                                revisao.registro_da_revisao(request.user))
    else:
        res = revisao.registrar_tempo(request.user, segundos, agora=hora,
                                      conferir_cronometro=agora - hora < ATRASO_SEM_CONFERIR)
        if chave and segundos:
            EnvioRevisao.objects.get_or_create(usuario=request.user, chave=chave)
            EnvioRevisao.objects.filter(usuario=request.user,
                                        criado_em__lt=agora - timedelta(days=30)).delete()
    r = res.registro
    hoje = timezone.localdate(agora) == timezone.localdate(hora)
    return JsonResponse({
        "gravou": res.gravou, "motivo": res.motivo,
        # O total do dia só faz sentido na tela quando a rodada foi hoje.
        "minutos_hoje": res.minutos_hoje if hoje else revisao.minutos_hoje(request.user),
        "habito": bool(r and r.meta_semanal),
        "url": reverse("editar_registro", args=[r.id]) if r else "",
        "registro_id": r.id if r else None,
    })


def _favorito(request) -> str:
    """O favorito (bookmarklet) "＋ Cartão": manda a seleção da página para /cartoes/novo/."""
    base = request.build_absolute_uri(reverse("novo_cartao"))
    return ("javascript:(()=>{const s=String(getSelection()).trim();"
            f"open('{base}?popup=1&text='+encodeURIComponent(s)+'&url='"
            "+encodeURIComponent(location.href),'cartao','width=480,height=720')})()")


FRENTE_CURTA = 200  # mais que isso, o texto compartilhado vira o exemplo


def _do_compartilhado(request) -> dict:
    """Preenche um cartão com o que veio do "Compartilhar" do Android ou do favorito:
    texto curto vira a frente; texto longo vira o exemplo (escolha a frente nele);
    o endereço vira a referência."""
    from urllib.parse import urlsplit

    nota_id = request.GET.get("anotacao", "")
    if nota_id:
        if not nota_id.isascii() or not nota_id.isdigit() or len(nota_id) > 18:
            raise Http404
        nota = get_object_or_404(Anotacao, usuario=request.user, pk=int(nota_id))
        return {"frente": nota.titulo or (nota.texto if len(nota.texto) <= 500 else ""),
                "exemplo": nota.texto[:5000] if nota.titulo or len(nota.texto) > 500 else "",
                "registro": nota.registro_id, "colecao": nota.colecao_id,
                "topicos_texto": ", ".join(nota.topicos.values_list("nome", flat=True))}

    texto = (request.GET.get("text") or request.GET.get("frente") or "").strip()
    url = (request.GET.get("url") or "").strip()
    if not url and texto.startswith("http") and " " not in texto:
        texto, url = "", texto  # alguns apps mandam só o link no texto
    if not url:  # outros mandam o link no fim do texto
        partes = texto.rsplit(None, 1)
        if len(partes) == 2 and partes[1].startswith(("http://", "https://")):
            texto, url = partes[0].strip(), partes[1]
    inicial = {"referencia": (urlsplit(url).netloc or url)[:100] if url else ""}
    if len(texto) <= FRENTE_CURTA:
        inicial["frente"] = texto
    else:
        inicial["exemplo"] = texto[:5000]
    contexto = (request.GET.get("exemplo") or "").strip()
    if contexto and contexto != texto:  # seleção numa anotação: o bloco inteiro (ADR 0067)
        inicial["exemplo"] = contexto[:5000]
    ultimo = request.session.get("cartao_ultimo_registro")
    pedido = request.GET.get("item", "")
    if pedido.isdigit() and request.user.registros.filter(id=int(pedido)).exists():
        inicial["registro"] = int(pedido)  # "→ cartão" do Diário (ADR 0061)
    elif ultimo and request.user.registros.filter(id=ultimo).exists():
        inicial["registro"] = ultimo
    return inicial


@login_required
@never_cache
def novo(request):
    """Novo cartão a partir de texto de fora: alvo do "Compartilhar" do Android (PWA
    share_target) e do favorito "＋ Cartão" no computador (ADR 0027)."""
    popup = request.GET.get("popup") == "1" or request.POST.get("popup") == "1"
    if request.GET.get("salvo"):
        return render(request, "tracker/novo_cartao.html", {"salvo": True, "popup": popup})
    form = CartaoForm(request.POST or None, usuario=request.user,
                      initial=None if request.method == "POST" else _do_compartilhado(request))
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            r = cartoes.guardar(request.user, d["frente"], d["verso"], d["exemplo"],
                                registro_id=d["registro"], referencia=d["referencia"],
                                colecao_id=d["colecao"],
                                topicos=servicos.topicos_de_texto(d["topicos_texto"]))
        except servicos.NaoEncontrado:
            raise Http404 from None
        except servicos.Invalido as e:
            form.add_error("frente", str(e))
        else:
            request.session["cartao_ultimo_registro"] = d["registro"]
            if popup:
                return redirect(reverse("novo_cartao") + "?salvo=1&popup=1")
            if r.criado:
                messages.success(request, f"Cartão “{r.cartao.frente}” guardado.")
            else:
                messages.info(request, f"Você já tinha um cartão “{r.cartao.frente}”.")
            return redirect("cartoes")
    return render(request, "tracker/novo_cartao.html", {"form": form, "popup": popup})


@login_required
@require_POST
def previa(request):
    """Prévia do cartão enquanto se escreve (ADR 0079): o mesmo HTML da revisão."""
    return JsonResponse({campo: cartoes.html(request.POST.get(campo, "")[:5000])
                         for campo in ("frente", "verso", "exemplo")})
