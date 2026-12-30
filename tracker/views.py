"""Páginas web. As views só traduzem HTTP <-> serviços; as regras ficam em servicos.py."""

import base64
from datetime import date, timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Max, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import content_disposition_header, url_has_allowed_host_and_scheme
from django.utils.text import slugify
from django.views.decorators.http import require_http_methods, require_POST

from . import (
    avisos,
    backup_portatil,
    cartoes,
    catalogo,
    citacoes,
    colecoes,
    consultas,
    desafios,
    diario,
    envios,
    estudo,
    exportar_md,
    exportar_sessoes,
    importar_outros,
    indicacoes,
    portabilidade,
    publicacoes,
    referencias,
    servicos,
    termo,
)
from .forms import (
    SUGESTOES_INTERESSES,
    AdicionarForm,
    BoasVindasForm,
    CadastroForm,
    CartaoForm,
    ColecaoForm,
    ContaForm,
    EntradaForm,
    ItemForm,
    MetaAnualForm,
    RegistroForm,
    SessaoForm,
    TopicosForm,
)
from .markdown import renderizar as renderizar_markdown
from .models import (
    CATEGORIA_POR_TIPO,
    ROTULOS_POR_TIPO,
    Autor,
    Consulta,
    Desafio,
    Item,
    Medida,
    Registro,
    Sessao,
    Status,
    TipoItem,
    Topico,
    Veiculo,
    Visibilidade,
)
from .offline import guardar_offline
from .recursos import requer_recurso, vitrine


@guardar_offline
def inicio(request):
    """Início: o que fazer hoje (ADR 0041). Hábitos que faltam, continuar, cartões que
    vencem e a semana numa linha. A biblioteca (Itens · Coleções) fica em outra página."""
    if not request.user.is_authenticated:
        return redirect("entrar")
    from . import cartoes, diario

    of = estudo.ofensiva(request.user)
    hoje = timezone.localdate()
    do_dia = estudo.do_dia(request.user)
    return render(request, "tracker/inicio.html", {
        "hoje": hoje, "ontem": hoje - timedelta(days=1),
        "passos": servicos.cartao_de_passos(request.user),
        "do_dia": do_dia,
        # Com a revisão como hábito ainda por fazer hoje, o número de cartões vai para a linha
        # dela e a do Caderno sai, para não haver duas entradas para a mesma coisa. Feito o
        # hábito, a linha volta com o que sobrou (rodada de usabilidade, ADR 0131).
        "revisao_no_dia": any(d.revisao and not d.feito for d in do_dia),
        "continuar": estudo.para_continuar(request.user),
        "cartoes_hoje": cartoes.para_hoje(request.user).count(),
        "desafios": desafios.andamentos(request.user) if settings.RECURSOS["social"] else [],
        # Indicações de amigos (ADR 0111): as mais novas; o resto fica na aba Amigos.
        "indicacoes": (indicacoes.recebidas(request.user, indicacoes.NO_INICIO + 1)
                       if settings.RECURSOS["social"] else []),
        "retornos": indicacoes.retornos(request.user) if settings.RECURSOS["social"] else [],
        # Última anotação dos últimos 3 dias: o Caderno no Início (ADR 0061).
        "ultima_nota": diario.ultima_anotacao(request.user, hoje - timedelta(days=2)),
        "ofensiva": of,
        "minutos_semana": of.semana_atual.minutos,
        # Conta nova (rodada 43): os números só aparecem depois da primeira sessão.
        "ja_estudou": Sessao.objects.filter(usuario=request.user).exists(),
        # faixa da semana no topo (revisão de design, ADR 0081)
        "minha_semana": [(letra, feito, i == hoje.weekday(), i > hoje.weekday())
                         for i, (letra, feito) in enumerate(zip(
                             "STQQSSD", estudo.semana_de(request.user, hoje)[0].semana,
                             strict=True))],
        "n_registros": Registro.objects.filter(usuario=request.user).count(),
        # Seções com data, num bloco recolhido no fim (adendo à ADR 0127).
        "prazos": colecoes.prazos_do_inicio(request.user, hoje),
    })


@requer_recurso("cadastro")
def cadastro(request):
    form = CadastroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("boas_vindas")
    return render(request, "registration/cadastro.html", {"form": form})


@login_required
def boas_vindas(request):
    form = BoasVindasForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            r = servicos.concluir_boas_vindas(
                request.user,
                doi_ou_url=d["doi_ou_url"],
                titulo=d["titulo"],
                interesses=servicos.topicos_de_texto(d["interesses"]),
                dias_por_semana=d["dias_por_semana"],
                publico=d["publico"],
                pratica=d["pratica"],
            )
        except servicos.Invalido as e:
            form.add_error("titulo", str(e))
        else:
            if r:
                messages.success(request, f"“{r.item.titulo}” está na sua lista, em andamento.")
            return redirect("meus_itens")
    return render(request, "tracker/boas_vindas.html",
                  {"form": form, "sugestoes": SUGESTOES_INTERESSES})


@login_required
@require_POST
def previa_markdown(request):
    """Pré-visualização das notas: mesmo renderizador e sanitizador da exibição."""
    texto = request.POST.get("texto", "")[:20000]
    return HttpResponse(renderizar_markdown(texto), content_type="text/html; charset=utf-8")


@login_required
@require_POST
def ocultar_passos(request):
    servicos.ocultar_proximos_passos(request.user)
    return redirect("meus_itens")


FILTROS_ITENS = ("tipo", "status", "topico", "q", "colecao", "vis", "produzindo", "minhas")
# Escolha múltipla no filtro (ADR 0130): aceitam vários valores (tipo=livro&tipo=artigo).
FILTROS_MULTIPLOS = ("tipo", "status", "vis")


NENHUM = "nenhum"  # grupo com todas as fichas desmarcadas: não mostra nada (adendo à ADR 0130)


def _valores_filtro(request, chave: str, validos) -> list[str]:
    """Os valores marcados de um grupo do filtro, sem repetição e só os válidos.
    Lista vazia quer dizer todos (todas as fichas marcadas); [NENHUM], nenhum (adendo à
    ADR 0130: as fichas começam marcadas e desmarcar esconde)."""
    vistos: list[str] = []
    for v in request.GET.getlist(chave):
        if v in validos and v not in vistos:
            vistos.append(v)
    if not vistos and NENHUM in request.GET.getlist(chave):
        return [NENHUM]
    return vistos


def _normalizar_formulario(request):
    """O painel do celular manda as fichas marcadas e, em `opcoes_<grupo>`, as que estavam à
    vista. Todas marcadas vira "todos" (sem parâmetro); nenhuma vira NENHUM. Devolve a URL
    limpa, ou None quando o pedido não veio do painel."""
    if not any(k.startswith("opcoes_") for k in request.GET):
        return None
    params = request.GET.copy()
    for chave in FILTROS_MULTIPLOS:
        opcoes = params.pop(f"opcoes_{chave}", None)
        if opcoes is None:
            continue
        vistas = [o for o in opcoes[-1].split(",") if o]
        marcadas = [v for v in params.getlist(chave) if v and v != NENHUM]
        if not marcadas:
            params.setlist(chave, [NENHUM])
        elif set(vistas) <= set(marcadas):
            params.pop(chave, None)
        else:
            params.setlist(chave, marcadas)
    return f"{reverse('meus_itens')}?{params.urlencode()}"


def _fichas(request, chave: str, opcoes: list[tuple], marcados: list[str]) -> list[tuple]:
    """(valor, rótulo, n, marcado, link) de um grupo. Sem filtro, todas aparecem marcadas;
    o link marca ou desmarca a ficha a partir do que está à vista (adendo à ADR 0130)."""
    valores = [o[0] for o in opcoes]
    efetivo = set(valores) if not marcados else {v for v in marcados if v != NENHUM}
    fichas = []
    for valor, rotulo, n in opcoes:
        novo = efetivo ^ {valor}
        fichas.append((valor, rotulo, n, valor in efetivo,
                       _com_grupo(request, chave, [v for v in valores if v in novo], valores)))
    return fichas


def _com_grupo(request, chave: str, marcadas: list[str], valores: list[str]) -> str:
    """A URL atual com o grupo `chave` trocado por `marcadas` (todas = sem parâmetro)."""
    params = request.GET.copy()
    if set(valores) <= set(marcadas):
        params.pop(chave, None)
    else:
        params.setlist(chave, marcadas or [NENHUM])
    params["f"] = "1"
    return "?" + params.urlencode()


def _filtro_lembrado(request) -> dict[str, list[str]]:
    """O filtro como fica guardado na sessão: listas nos grupos múltiplos e o último valor nos
    outros (a chave de Produção manda "0" e "" juntos quando ligada; vale o último)."""
    guardado = {}
    for k in FILTROS_ITENS:
        if k in FILTROS_MULTIPLOS:
            valores = [v for v in request.GET.getlist(k) if v]
        else:
            valores = [request.GET[k]] if request.GET.get(k) else []
        if valores:
            guardado[k] = valores
    return guardado


def _resumo_do_filtro(tipos: list[str], status: list[str], vis: list[str],
                      esconder_producao: bool, esconder_minhas: bool = False) -> str:
    """O que o botão "Filtrar" do celular mostra (ADR 0130): "Artigos + Livros · Em andamento".
    Três ou mais de um grupo viram a contagem ("3 tipos"), para o botão não cortar."""
    partes = []
    if esconder_producao:
        partes.append("Produzindo oculto")
    if esconder_minhas:
        partes.append("Publicações ocultas")
    for marcados, nome in ((tipos, "tipos"), (status, "status"), (vis, "")):
        if len(marcados) > 2:
            partes.append(f"{len(marcados)}\u00a0{nome}")  # "3 tipos" não quebra
        elif marcados:
            partes.append(" + ".join(marcados))
    return " · ".join(partes)


def _rotulos_marcados(marcados: list[str], fichas: list[tuple], nenhum: str) -> list[str]:
    """Os rótulos que o resumo do botão mostra: nenhum para "todos", a frase para NENHUM."""
    if marcados == [NENHUM]:
        return [nenhum]
    return [f[1] for f in fichas if f[0] in marcados]


@login_required
@guardar_offline
def meus_itens(request):
    arquivados = request.GET.get("arquivados") == "1"
    limpa = _normalizar_formulario(request)
    if limpa:
        return redirect(limpa)
    # Lembra o último filtro (ex.: Livros · Em andamento): voltar a Itens reabre nele.
    if not arquivados:
        if "f" in request.GET or any(k in request.GET for k in FILTROS_ITENS):
            request.session["filtro_itens"] = _filtro_lembrado(request)
        elif request.session.get("filtro_itens"):
            # Filtros lembrados antes da ADR 0130 guardavam um texto só; vira lista de um.
            destino = {k: v if isinstance(v, list) else [v]
                       for k, v in request.session["filtro_itens"].items()}
            destino.update({k: request.GET.getlist(k) for k in request.GET})
            return redirect(f"{reverse('meus_itens')}?{urlencode(destino, doseq=True)}")
    tipos_validos = {v for v, _ in TipoItem.choices}
    tipos_marcados = _valores_filtro(request, "tipo", tipos_validos)
    status_marcados = _valores_filtro(request, "status", Status.values)
    vis_marcadas = (_valores_filtro(request, "vis", Visibilidade.values)
                    if settings.RECURSOS["social"] else [])
    if set(vis_marcadas) >= set(Visibilidade.values):
        vis_marcadas = []  # públicos e privados juntos são todos
    # "Minhas publicações" (adendo à ADR 0130): botão como o Produzindo. Ligado (padrão) mostra
    # tudo; desligado, "minhas=0", esconde as obras de que a pessoa é autora.
    esconder_minhas = request.GET.get("minhas") == "0"
    autoria_marcadas = [servicos.OUTRAS_OBRAS] if esconder_minhas else []
    topico = request.GET.get("topico") or None
    texto = request.GET.get("q") or None
    # Marca "Produzindo" (ADR 0114, adendo): um botão de ligar e desligar. Ligado (padrão)
    # mostra tudo; desligado, "produzindo=0", esconde as obras marcadas.
    esconder_producao = request.GET.get("produzindo") == "0"
    minhas = list(request.user.colecoes.order_by("nome").values_list("id", "nome"))
    if request.GET.get("colecao") == servicos.SEM_COLECAO:
        colecao = (servicos.SEM_COLECAO, "Sem coleção")
    else:
        colecao = next((c for c in minhas if str(c[0]) == request.GET.get("colecao")), None)
    visao = servicos.visao(request.user, "meus", request.GET.get("visao"))
    if visao == "kanban":
        status_marcados = []  # no kanban, os estados são as colunas
    registros = servicos.meus_registros(request.user, status_marcados, topico, texto, arquivados,
                                        tipos_marcados, colecao[0] if colecao else None,
                                        vis_marcadas, False if esconder_producao else None,
                                        autoria_marcadas)
    if visao == "tabela":
        registros = servicos.ordenar(registros, request.GET.get("ordem"))
    elif visao != "kanban":  # no kanban, cada coluna segue pelo último mexido
        registros = servicos.ordem_padrao(registros)
    colunas = None
    if visao == "kanban":
        lista = list(registros)
        colunas = [
            (v, rotulo, [r for r in lista if r.status == v])
            for v, rotulo in Status.choices
        ]
    base = Registro.objects.filter(usuario=request.user, arquivado=arquivados)
    recorte = base.filter(item__tipo__in=tipos_marcados) if tipos_marcados else base
    n_produzindo = recorte.filter(producao=True).count()
    if esconder_producao:
        recorte = recorte.filter(producao=False)
    if colecao and colecao[0] == servicos.SEM_COLECAO:
        recorte = servicos.sem_colecao(recorte)
    elif colecao:
        recorte = recorte.filter(entradas__colecao_id=colecao[0])
    # Público/privado e autoria contam dentro do status escolhido e um do outro; o status
    # conta dentro dos dois.
    no_status = recorte.filter(status__in=status_marcados) if status_marcados else recorte
    por_vis = dict(servicos.filtrar_autoria(no_status, request.user, autoria_marcadas)
                   .values_list("visibilidade").annotate(n=Count("id")))
    na_vis = no_status.filter(visibilidade__in=vis_marcadas) if vis_marcadas else no_status
    n_minhas = na_vis.filter(id__in=servicos.minhas_obras(request.user)).count()
    por_autoria = {servicos.MINHAS_OBRAS: n_minhas,
                   servicos.OUTRAS_OBRAS: na_vis.count() - n_minhas}
    if vis_marcadas:
        recorte = recorte.filter(visibilidade__in=vis_marcadas)
    recorte = servicos.filtrar_autoria(recorte, request.user, autoria_marcadas)
    contagem = dict(
        recorte
        .values_list("status")
        .annotate(n=Count("id"))
    )
    topicos = Topico.objects.filter(registros__usuario=request.user).distinct()
    tipos = servicos.tipos_na_biblioteca(request.user, arquivados)
    # Status com 0 ficam de fora, a menos que estejam no filtro (o link é quem os desmarca).
    abas = _fichas(request, "status", [(v, rotulo, contagem.get(v, 0)) for v, rotulo in
                                       Status.choices
                                       if contagem.get(v, 0) or v in status_marcados],
                   status_marcados)
    visibilidades = _fichas(request, "vis", [(v, rotulo, por_vis.get(v, 0)) for v, rotulo in (
        (Visibilidade.PUBLICO, "Públicos"), (Visibilidade.PRIVADO, "Privados"))], vis_marcadas)
    fichas_tipo = _fichas(request, "tipo", tipos, tipos_marcados)
    minhas_ids = set(servicos.minhas_obras(request.user).filter(arquivado=arquivados)
                     .values_list("id", flat=True))
    # O botão só aparece para quem tem alguma obra sua na Biblioteca, ou já o desligou.
    tem_autoria = bool(minhas_ids) or esconder_minhas
    resumo = _resumo_do_filtro(
        _rotulos_marcados(tipos_marcados, fichas_tipo, "Nenhum tipo"),
        _rotulos_marcados(status_marcados, abas, "Nenhum status"),
        _rotulos_marcados(vis_marcadas, visibilidades, "Nenhuma visibilidade"),
        esconder_producao, esconder_minhas)
    grupos = {chave: {"todas": _com_grupo(request, chave, [f[0] for f in fichas],
                                          [f[0] for f in fichas]),
                      "nenhuma": _com_grupo(request, chave, [], [f[0] for f in fichas]),
                      "alguma": any(f[3] for f in fichas)}
              for chave, fichas in (("tipo", fichas_tipo), ("status", abas),
                                    ("vis", visibilidades))}
    # Para o "Mostrar N itens" do painel: tipo, status, visibilidade, produção e autoria de cada
    # item dentro da busca, do tópico e da coleção (só códigos, nada de título nem id).
    universo = [[t, st, v, p, servicos.MINHAS_OBRAS if i in minhas_ids else servicos.OUTRAS_OBRAS]
                for i, t, st, v, p in servicos.meus_registros(
                    request.user, None, topico, texto, arquivados, None,
                    colecao[0] if colecao else None, None, None).values_list(
                        "id", "item__tipo", "status", "visibilidade", "producao")]
    return render(
        request,
        "tracker/meus_itens.html",
        {
            "registros": registros,
            "visao": visao,
            "colunas": colunas,
            "form": _com_tipos(AdicionarForm(
                initial={"visibilidade": servicos.perfil_de(request.user).visibilidade_padrao,
                         "doi_ou_url": request.GET.get("doi_ou_url", "")[:1000]}
            ), request.user),
            "abas": abas,
            "total": sum(contagem.values()),
            "grupos_filtro": grupos,
            "todos_status": Status.choices,
            "universo_filtro": universo,
            "com_busca": bool(texto or topico or colecao),
            "status_marcados": status_marcados,
            # Com um status só, a capa não repete o status (ADR 0130: com dois, repete).
            "status_unico": status_marcados[0] if len(status_marcados) == 1 else None,
            "tipos_marcados": tipos_marcados,
            "vis_marcadas": vis_marcadas,
            "esconder_minhas": esconder_minhas,
            "n_minhas": por_autoria[servicos.MINHAS_OBRAS],
            "tem_autoria": tem_autoria,
            "resumo_filtro": resumo,
            "esconder_producao": esconder_producao,
            "n_produzindo": n_produzindo,
            "tem_producao": esconder_producao or base.filter(producao=True).exists(),
            "visibilidades": visibilidades,
            "colecoes_filtro": minhas,
            "colecao_atual": colecao,
            "tipos": fichas_tipo,
            "total_geral": base.count(),
            "topico_atual": topico,
            "texto": texto or "",
            "topicos": topicos,
            "tempos": estudo.minutos_por_registro(request.user),
            "atalhos": servicos.atalhos_novo(request.user),
            "arquivados": arquivados,
            "n_arquivados": Registro.objects.filter(usuario=request.user, arquivado=True).count(),
            # Conta nova: sem filtros, busca nem visões com "0" (ADR 0113).
            "vazia": not arquivados and not Registro.objects.filter(usuario=request.user).exists(),
        },
    )


@login_required
@require_POST
def arquivar_registro(request, registro_id):
    arquivar = request.POST.get("acao") != "desarquivar"
    r = _404(servicos.arquivar, request.user, registro_id, arquivar)
    if arquivar:
        messages.success(request, f"“{r.item.titulo}” arquivado: saiu da lista de itens, "
                                  "mas continua nas coleções e no seu histórico.")
        return redirect("meus_itens")
    messages.success(request, f"“{r.item.titulo}” voltou para a lista de itens.")
    return redirect("editar_registro", r.id)


@login_required
@require_POST
@requer_recurso("social")
def visibilidade_registro(request, registro_id):
    """Troca de visibilidade com um toque, pelo menu ⋯ do item (ADR 0075)."""
    valor = request.POST.get("visibilidade", "")
    if valor not in Visibilidade.values:
        return redirect("editar_registro", registro_id)
    r = _404(servicos.atualizar_registro, request.user, registro_id, visibilidade=valor)
    if valor == Visibilidade.PUBLICO:
        messages.success(request, "Agora público: aparece no seu perfil e para quem segue você. "
                                  "Anotações e cartões continuam só seus.")
    else:
        messages.success(request, "Agora privado: só você vê este item.")
    return redirect("editar_registro", r.id)


@login_required
@require_POST
def quero_estudar(request, item_id):
    _404(servicos.item_visivel, request.user, item_id)
    registro, criado = _404(servicos.registrar_item, request.user, item_id)
    if criado:
        messages.success(request, f"“{registro.item.titulo}” adicionado à sua lista.")
    return redirect("editar_registro", registro.id)


@login_required
@require_http_methods(["GET", "POST"])
def adicionar(request):
    # Quem abre o endereço direto (favorito, atalho, voltar do navegador) cai no quadro de
    # novo item, em vez de ver o erro 405 (ADR 0113).
    if request.method == "GET":
        return redirect(reverse("meus_itens") + "#novo")
    form = AdicionarForm(request.POST)
    # Vindo da página de uma coleção: o item novo já entra nela (e na seção escolhida).
    colecao = None
    if request.POST.get("colecao_id"):
        try:
            colecao = colecoes.minha_colecao(request.user, int(request.POST["colecao_id"]))
        except (ValueError, colecoes.NaoEncontrado):
            raise Http404 from None
    voltar = reverse("colecao", args=[colecao.id]) if colecao else reverse("meus_itens")
    if form.is_valid() and form.cleaned_data["status"] == publicacoes.ESCREVI:
        return _adicionar_obra(request, form.cleaned_data, voltar)
    if form.is_valid():
        d = form.cleaned_data
        try:
            registro, criado = servicos.adicionar(
                request.user,
                d["doi_ou_url"],
                titulo=d["titulo"],
                tipo=d["tipo"] or None,
                status=d["status"],
                visibilidade=d["visibilidade"],
                topicos=servicos.topicos_de_texto(d["topicos"]),
                autores=catalogo.autores_de_texto(d["autores"]),
            )
        except servicos.Invalido as e:
            messages.error(request, str(e))
            # Volta com o DOI/ISBN já digitado (ou lido pela câmera): só falta o título.
            return redirect(f"{voltar}?{urlencode({'doi_ou_url': d['doi_ou_url']})}#novo")
        if d.get("medida"):
            servicos.atualizar_registro(request.user, registro.id, medida=d["medida"])
        if d.get("producao"):  # "Estou produzindo" (ADR 0114)
            servicos.atualizar_registro(request.user, registro.id, producao=True)
        if colecao:
            secao_id = request.POST.get("secao_id") or None
            try:
                entrada = colecoes.adicionar_a_colecao(
                    request.user, colecao.id, registro.id,
                    secao_id=int(secao_id) if secao_id else None)
            except (ValueError, colecoes.NaoEncontrado):
                entrada = colecoes.adicionar_a_colecao(request.user, colecao.id, registro.id)
            quem = f"“{registro.item.titulo}”"
            texto = (f"{quem} adicionado à coleção." if criado
                     else f"{quem} já estava na sua lista; agora está na coleção.")
            messages.success(request, texto)
            return redirect(f"{voltar}#entrada-{entrada.id}")
        if criado:
            messages.success(request, f"“{registro.item.titulo}” adicionado.")
        else:
            messages.info(request, "Esse item já estava na sua lista.")
        return redirect("editar_registro", registro.id)
    erros = form.non_field_errors()
    messages.error(request, erros[0] if erros else "Confira os campos do formulário.")
    return redirect(voltar)


def _adicionar_obra(request, d, voltar):
    """"Eu escrevi" (ADR 0090): cadastra a obra no catálogo, sem registro, e liga a pessoa
    como autora. Se não dá para saber qual dos autores é ela, pergunta."""
    try:
        item, _ = servicos.obter_ou_criar_item(
            request.user, d["doi_ou_url"], d["titulo"], d["tipo"] or None,
            catalogo.autores_de_texto(d["autores"]))
    except servicos.Invalido as e:
        messages.error(request, str(e))
        return redirect(f"{voltar}?{urlencode({'doi_ou_url': d['doi_ou_url']})}#novo")
    if item.isbn and not item.capa:
        from . import capas

        capas.buscar_capa_oficial(item)
    if publicacoes.assumir_sem_perguntar(request.user, item) is None:
        return redirect("sou_autor", item.id)
    messages.success(request, f"“{item.titulo}” está nas suas publicações.")
    return redirect("item", item.id)


@login_required
def sou_autor(request, item_id):
    """"Sou autor desta obra": qual dos autores é você (ADR 0090)."""
    item = _404(servicos.item_visivel, request.user, item_id)
    if request.method == "POST":
        escolha = request.POST.get("autor", "")
        try:
            publicacoes.marcar_autoria(
                request.user, item.id, int(escolha) if escolha.isdigit() else None)
        except servicos.Invalido as e:
            messages.error(request, str(e))
        else:
            messages.success(request, f"“{item.titulo}” está nas suas publicações.")
            return redirect(_voltar_para(request, reverse("item", args=[item.id])))
    sugerido = publicacoes.sugestao(request.user, item)
    return render(request, "tracker/sou_autor.html", {
        "item": item, "sugerido": sugerido, "meu_autor": publicacoes.meu_autor(request.user),
        "pode_mudar": publicacoes.pode_mudar_autoria(request.user, item),
        "voltar": _voltar_para(request, reverse("item", args=[item.id]))})


# Itens em que a pessoa respondeu "Não sou eu" ao aviso "É você?" (adendo à ADR 0090). Fica
# na sessão: some até a pessoa entrar de novo, e não precisa de tabela.
AUTORIA_DISPENSADA = "autoria_dispensada"


@login_required
@require_POST
def dispensar_autoria(request, item_id):
    lista = [i for i in request.session.get(AUTORIA_DISPENSADA, []) if i != item_id]
    request.session[AUTORIA_DISPENSADA] = (lista + [item_id])[-200:]
    return redirect(_voltar_para(request, reverse("item", args=[item_id])))


@login_required
@require_POST
def sou_eu(request, autor_id):
    try:
        autor = publicacoes.sou_eu(request.user, autor_id)
    except servicos.NaoEncontrado:
        raise Http404 from None
    except servicos.Invalido as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"Pronto: as obras de {autor.nome_completo} são suas "
                                  "publicações.")
    return redirect("autor", autor_id)


@login_required
@require_POST
def nao_sou_eu(request):
    publicacoes.nao_sou_eu(request.user)
    messages.success(request, "Ligação desfeita. Suas obras continuam no catálogo.")
    return redirect(_voltar_para(request, reverse("conta")))


def _com_tipos(form, usuario):
    """Ordena o campo tipo pelo uso da pessoa (os mais usados primeiro)."""
    form.fields["tipo"].choices = servicos.tipos_por_uso(usuario, form.fields["tipo"].choices)
    return form


def _meu_registro_ou_404(request, registro_id):
    try:
        return servicos.meu_registro(request.user, registro_id)
    except servicos.NaoEncontrado:
        raise Http404 from None


def _salvar_registro(request, registro, d) -> None:
    servicos.atualizar_registro(
        request.user,
        registro.id,
        status=d["status"],
        avaliacao=d["avaliacao"],
        limpar_avaliacao=d["avaliacao"] is None,
        notas=d["notas"],
        visibilidade=d["visibilidade"],
        # Os tópicos ficam no topo da página (ADR 0056); só mudam se vierem no envio.
        topicos=(servicos.topicos_de_texto(d["topicos_texto"])
                 if "topicos_texto" in request.POST else None),
        iniciado_em=d["iniciado_em"], concluido_em=d["concluido_em"],
        # Prazo do item (ADR 0129): só muda quando o campo de Detalhes veio no envio.
        **({"terminar_ate": d["terminar_ate"]} if "terminar_ate" in request.POST else {}),
        # A caixa desmarcada não vem no envio; só conta quando Detalhes veio junto (ADR 0114).
        producao=d["producao"] if "producao_no_envio" in request.POST else None,
    )


@login_required
@require_POST
def topicos_do_registro(request, registro_id):
    registro = _meu_registro_ou_404(request, registro_id)
    servicos.atualizar_registro(request.user, registro.id, topicos=servicos.topicos_de_texto(
        request.POST.get("topicos_texto", "")))
    messages.success(request, "Tópicos salvos.")
    return redirect(_voltar_para(request, reverse("editar_registro", args=[registro.id])))


def _eh_revisao(usuario, registro_id: int) -> bool:
    from .revisao import registro_da_revisao

    r = registro_da_revisao(usuario)
    return r is not None and r.id == registro_id


def _pagina_da_revisao(request, registro):
    """A página da "Revisão de cartões" (ADR 0131): prática do próprio app, sem os campos de
    obra; o tempo vem da tela Revisar."""
    from . import cartoes
    from .revisao import minutos_hoje

    tem_sessao = registro.sessoes.exists()
    return render(request, "tracker/revisao_item.html", {
        "registro": registro,
        "tempo_total": estudo.minutos_por_registro(request.user).get(registro.id, 0),
        "minutos_hoje": minutos_hoje(request.user),
        "cartoes_hoje": cartoes.para_hoje(request.user).count(),
        "semana": estudo.semanas([registro])[registro.id] if registro.meta_semanal else None,
        "forca": estudo.forca_do_habito(registro),
        "calendario": estudo.calendario(request.user, dias=182, registro_id=registro.id)
        if tem_sessao else None,
    })


@login_required
@guardar_offline
def editar_registro(request, registro_id):
    registro = _meu_registro_ou_404(request, registro_id)
    if request.method != "POST" and _eh_revisao(request.user, registro.id):
        return _pagina_da_revisao(request, registro)
    form = RegistroForm(request.POST or None, instance=registro)
    # Os campos da ficha aparecem na aba Estudo, fora do <form> das notas (ADR 0075).
    for campo in ("status", "avaliacao", "visibilidade", "iniciado_em", "concluido_em",
                  "terminar_ate"):
        if campo in form.fields:
            form.fields[campo].widget.attrs["form"] = "form-registro"
    # O prazo não pode ir para o passado; um prazo que já passou continua lá até a pessoa mudar.
    hoje = timezone.localdate()
    if not (registro.terminar_ate and registro.terminar_ate < hoje):
        form.fields["terminar_ate"].widget.attrs["min"] = hoje.isoformat()
    tempo_total = estudo.minutos_por_registro(request.user).get(registro.id, 0)
    semana = estudo.semanas([registro])[registro.id] if registro.meta_semanal else None
    previsao = estudo.previsao(registro)
    tem_sessao = registro.sessoes.exists()
    busca_consulta = request.GET.get("consulta", "").strip()[:200]
    automatico = request.headers.get("X-Salvamento") == "automatico"
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            _salvar_registro(request, registro, d)
        except servicos.Invalido as e:
            form.add_error(None, str(e))
        else:
            if automatico:
                return JsonResponse({"ok": True})
            messages.success(request, "Registro salvo.")
            return redirect("editar_registro", registro.id)
    if automatico:  # salvamento automático das notas e campos (sem recarregar a página)
        erros = [str(e) for lista in form.errors.values() for e in lista]
        return JsonResponse({"ok": False, "erro": erros[0] if erros else "inválido"}, status=400)
    return render(
        request,
        "tracker/editar_registro.html",
        {
            "form": form,
            "form_topicos": TopicosForm(registro=registro),
            "registro": registro,
            "nas_colecoes": registro.colecoes.all(),
            "outras_colecoes": colecoes.minhas_colecoes(request.user).exclude(
                entradas__registro=registro
            ),
            "sessao_form": SessaoForm(),
            "sessoes": estudo.sessoes_do_registro(request.user, registro.id),
            "diario": registro.sessoes.exclude(nota="").order_by("-data", "-id"),
            "tempo_total": tempo_total,
            "previsao": previsao,
            "prazo": estudo.prazo(registro, previsao),
            "hoje": hoje,
            "semana": semana,
            "forca": estudo.forca_do_habito(registro),
            "calendario": estudo.calendario(request.user, dias=182, registro_id=registro.id)
            if tem_sessao else None,
            "cartoes_do_item": list(cartoes.listar(request.user, registro_id=registro.id)),
            "cartao_form": CartaoForm(usuario=request.user),
            "medidas": Medida.choices,
            "refs": citacoes.resumo(registro.item, request.user),
            # Autoria à vista (adendo de 24/12/2026 à ADR 0090): link em Detalhes e "É você?".
            "autoria": publicacoes.autoria_no_registro(
                request.user, registro.item, request.session.get(AUTORIA_DISPENSADA, [])),
            # "Quem mais estuda" só quando há mais alguém (rodada 43): uma tese só sua não tem.
            "outros_estudam": registro.item.registros.exclude(usuario=request.user).exists(),
            "tipos_com_referencias": citacoes.TIPOS_COM_REFERENCIAS,
            # Consultas (ADR 0128): só da pessoa. A busca é um GET na própria página.
            "consultas": consultas.bloco(request.user, registro),
            "busca_consulta": busca_consulta,
            "candidatos_consulta": consultas.candidatos(request.user, registro, busca_consulta)
            if busca_consulta else None,
        },
    )


MAX_LOTE = 200


def _ids_do_lote(request) -> list[int]:
    valores = request.POST.getlist("r") or request.GET.getlist("r")
    return [int(v) for v in valores if str(v).isdigit()][:MAX_LOTE]


def _voltar_para(request, padrao: str | None = None):
    destino = request.POST.get("next") or request.GET.get("next") or ""
    if not url_has_allowed_host_and_scheme(destino, {request.get_host()}):
        destino = padrao or reverse("meus_itens")
    return destino


@login_required
@require_POST
def acao_em_lote(request):
    """Ação sobre vários itens selecionados na Biblioteca (ADR 0045). Cada id é conferido:
    só registros da própria pessoa entram."""
    from urllib.parse import urlencode

    from . import colecoes

    ids = list(Registro.objects.filter(usuario=request.user, id__in=_ids_do_lote(request))
               .values_list("id", flat=True))
    acao, valor = request.POST.get("acao", ""), request.POST.get("valor", "")
    if not ids:
        messages.error(request, "Nenhum item selecionado.")
        return redirect(_voltar_para(request))
    n = len(ids)
    plural = "ns" if n > 1 else "m"
    try:
        if acao == "arquivar":
            for i in ids:
                servicos.arquivar(request.user, i, True)
            messages.success(request, f"{n} ite{plural} arquivado{'s' if n > 1 else ''}.")
        elif acao == "status" and valor in Status.values:
            for i in ids:
                servicos.atualizar_registro(request.user, i, status=valor)
            messages.success(request, f"{n} ite{plural} em “{Status(valor).label}”.")
        elif acao == "visibilidade" and valor in Visibilidade.values:  # ADR 0045, adendo
            for i in ids:
                servicos.atualizar_registro(request.user, i, visibilidade=valor)
            messages.success(request, f"{n} ite{plural} agora {Visibilidade(valor).label.lower()}"
                                      f"{'s' if n > 1 else ''}.")
        elif acao == "colecao" and valor.isdigit():
            for i in ids:
                colecoes.adicionar_a_colecao(request.user, int(valor), i)
            nome = colecoes.minha_colecao(request.user, int(valor)).nome
            messages.success(request, f"{n} ite{plural} em “{nome}”.")
        elif acao == "remover":
            consulta = urlencode([("r", i) for i in ids] + [("next", _voltar_para(request))])
            return redirect(f"{reverse('remover_em_lote')}?{consulta}")
        else:
            messages.error(request, "Escolha uma ação.")
    except servicos.NaoEncontrado:
        raise Http404 from None
    except servicos.Invalido as e:
        messages.error(request, str(e))
    return redirect(_voltar_para(request))


@login_required
def remover_em_lote(request):
    """Confirmação antes de remover vários (não tem como desfazer), com o total que se perde."""
    from django.db.models import Sum

    registros = list(Registro.objects.filter(usuario=request.user, id__in=_ids_do_lote(request))
                     .select_related("item").order_by("item__titulo"))
    if not registros:
        raise Http404
    if request.method == "POST" and request.POST.get("confirmar") == "1":
        for r in registros:
            servicos.remover_registro(request.user, r.id)
        n = len(registros)
        messages.success(request, f"{n} ite{'ns' if n > 1 else 'm'} removido{'s' if n > 1 else ''} "
                                  "da sua lista.")
        return redirect(_voltar_para(request))
    sessoes = Sessao.objects.filter(registro__in=registros)
    return render(request, "tracker/remover_lote.html", {
        "registros": registros,
        "n_sessoes": sessoes.count(),
        "minutos": sessoes.aggregate(t=Sum("minutos"))["t"] or 0,
        "voltar": _voltar_para(request),
    })


@login_required
def remover_registro(request, registro_id):
    """Pede confirmação, mostrando o que se perde, antes de apagar (não tem como desfazer)."""
    from django.db.models import Sum

    registro = _meu_registro_ou_404(request, registro_id)
    if request.method == "POST" and request.POST.get("confirmar") == "1":
        titulo = registro.item.titulo
        servicos.remover_registro(request.user, registro_id)
        messages.success(request, f"“{titulo}” removido da sua lista.")
        return redirect("meus_itens")
    sessoes = registro.sessoes.all()
    return render(request, "tracker/remover_registro.html", {
        "registro": registro,
        "n_sessoes": sessoes.count(),
        "minutos": sessoes.aggregate(t=Sum("minutos"))["t"] or 0,
        "n_anotadas": sessoes.exclude(nota="").count(),
        "n_cartoes": registro.cartoes.count(),
        "n_colecoes": registro.entradas.count(),
    })


@vitrine
def detalhe_item(request, item_id):
    item = _404(servicos.item_visivel, request.user, item_id)
    publicos = item.registros.filter(visibilidade=Visibilidade.PUBLICO).select_related("usuario")
    logado = request.user.is_authenticated
    meu = item.registros.filter(usuario=request.user).first() if logado else None
    return render(
        request,
        "tracker/item.html",
        {
            "item": item,
            "avaliacoes": servicos.avaliacoes_publicas(item),
            # Visitante não vê quem registrou, só quantos (ADR 0119): os nomes ficam para
            # quem entrou, como o perfil (ADR 0117).
            "publicos": publicos if logado else None,
            "n_publicos": publicos.count(),
            "meu": meu,
            "sou_autor": logado and publicacoes.meu_autor(request.user) in item.lista_autores,
            "refs": citacoes.resumo(item, request.user),
        },
    )


@vitrine
def referencias_do_item(request, item_id):
    """O que o item cita e quem o cita, já filtrado para quem lê (ADR 0126). Para quem não
    entrou, só obras e números, como o resto da vitrine (ADR 0119)."""
    item = _404(servicos.item_visivel, request.user, item_id)
    meu = (item.registros.filter(usuario=request.user).first()
           if request.user.is_authenticated else None)
    refs = citacoes.listar(item, request.user)
    busca = request.GET.get("q", "").strip()[:200] if refs.pode_ligar else ""
    candidatos = None
    if busca:
        # Cada resultado com o registro do leitor, para dizer "Na sua biblioteca" só quando é.
        achados = citacoes.candidatos(request.user, item, busca)
        meus = citacoes._meus(request.user, {c.id for c in achados})
        candidatos = [citacoes.Linha(item=c, meu=meus.get(c.id)) for c in achados]
    return render(request, "tracker/referencias.html", {
        "item": item, "meu": meu, "refs": refs, "busca": busca,
        "candidatos": candidatos,
        # "Cadastrar e ligar": o que foi buscado vira o DOI/ISBN/link ou o título do cadastro.
        "busca_e_codigo": bool(busca) and citacoes.parece_codigo(busca),
        "tipos": TipoItem.choices,
    })


@login_required
@require_POST
def ligar_referencia(request, item_id):
    """Liga à mão uma obra do catálogo às referências do item (adendo da ADR 0126)."""
    item = _404(servicos.item_visivel, request.user, item_id)
    try:
        alvo = citacoes.ligar(request.user, item, int(request.POST.get("alvo_id", "0")))
    except (ValueError, citacoes.NaoPode) as e:
        messages.error(request, str(e) if isinstance(e, citacoes.NaoPode) else "Item inválido.")
    else:
        messages.success(request, f"Ligado: {alvo.alvo.titulo}.")
    return redirect("referencias", item.id)


@login_required
@require_POST
def cadastrar_referencia(request, item_id):
    """Cadastra uma obra que não está no catálogo e já a liga como referência (adendo da ADR
    0126). A obra entra na biblioteca de quem cadastrou, privada por padrão, como no "+ Novo"."""
    item = _404(servicos.item_visivel, request.user, item_id)
    volta = reverse("referencias", args=[item.id])
    if not citacoes.pode_ligar(request.user, item):
        messages.error(request, "Só quem tem o item na biblioteca liga referências a ele.")
        return redirect(volta)
    p = request.POST
    status = p.get("status") if p.get("status") in (Status.QUERO_ESTUDAR,
                                                    Status.CONCLUIDO) else Status.QUERO_ESTUDAR
    tipo = p.get("tipo") if p.get("tipo") in TipoItem.values else None
    try:
        registro, _ = servicos.adicionar(
            request.user, p.get("doi_ou_url", "")[:1000], titulo=p.get("titulo", "")[:500],
            tipo=tipo, status=status, autores=catalogo.autores_de_texto(p.get("autores", "")))
        ref = citacoes.ligar(request.user, item, registro.item_id)
    except (servicos.Invalido, citacoes.NaoPode) as e:
        messages.error(request, str(e))
        busca = p.get("doi_ou_url") or p.get("titulo") or ""
        return redirect(f"{volta}?{urlencode({'q': busca[:200]})}#ligar")
    messages.success(request, f"Cadastrado e ligado: {ref.alvo.titulo}. A obra entrou na sua "
                              "biblioteca.")
    return redirect(volta)


@login_required
@require_POST
def desfazer_referencia(request, ref_id):
    try:
        item = citacoes.desligar(request.user, ref_id)
    except citacoes.NaoPode:
        raise Http404 from None
    messages.success(request, "Tirada da lista de referências.")
    return redirect("referencias", item.id)


def _voltar_consulta(request, padrao_id: int) -> str:
    """De volta ao item de onde veio a ação (um dos dois lados da consulta), no bloco."""
    try:
        destino = servicos.meu_registro(request.user, int(request.POST.get("volta", padrao_id)))
    except (ValueError, servicos.NaoEncontrado):
        destino = servicos.meu_registro(request.user, padrao_id)
    return reverse("editar_registro", args=[destino.id]) + "#consultas"


@login_required
@require_POST
def ligar_consulta(request, registro_id):
    """Liga um item da Biblioteca como consultado ao estudar este (ADR 0128)."""
    registro = _meu_registro_ou_404(request, registro_id)
    try:
        c = consultas.ligar(request.user, registro.id, int(request.POST.get("para_id", "0")),
                            request.POST.get("nota", ""))
    except ValueError:
        messages.error(request, "Item inválido.")
    except consultas.NaoPode as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"Ligado: {c.para.item.titulo}.")
    return redirect(reverse("editar_registro", args=[registro.id]) + "#consultas")


@login_required
@require_POST
def link_consulta(request, registro_id):
    """Guarda um link solto como consultado, sem pôr na Biblioteca (ADR 0128)."""
    registro = _meu_registro_ou_404(request, registro_id)
    try:
        c = consultas.guardar_link(request.user, registro.id, request.POST.get("url", ""),
                                   request.POST.get("titulo", ""), request.POST.get("nota", ""))
    except consultas.NaoPode as e:
        messages.error(request, str(e))
        return redirect(reverse("editar_registro", args=[registro.id]) + "#consultas")
    messages.success(request, f"Link guardado: {c.titulo}.")
    return redirect(reverse("editar_registro", args=[registro.id]) + "#consultas")


@login_required
@require_POST
def nota_consulta(request, consulta_id):
    try:
        c = consultas.mudar_nota(request.user, consulta_id, request.POST.get("nota", ""))
    except consultas.NaoPode:
        raise Http404 from None
    messages.success(request, "Nota salva.")
    return redirect(_voltar_consulta(request, c.de_id))


@login_required
@require_POST
def desligar_consulta(request, consulta_id):
    try:
        c = consultas.desligar(request.user, consulta_id)
    except consultas.NaoPode:
        raise Http404 from None
    messages.success(request, "Ligação desfeita. Os dois itens continuam na Biblioteca."
                     if c.para_id else "Link tirado.")
    return redirect(_voltar_consulta(request, c.de_id))


@login_required
@require_POST
def consulta_para_biblioteca(request, consulta_id):
    try:
        c = consultas.por_na_biblioteca(request.user, consulta_id)
    except consultas.NaoPode as e:
        if not Consulta.objects.filter(pk=consulta_id, usuario=request.user).exists():
            raise Http404 from None
        messages.error(request, str(e))
        return redirect(_voltar_consulta(request, Consulta.objects.get(pk=consulta_id).de_id))
    messages.success(request, f"{c.para.item.titulo} entrou na sua Biblioteca, em Quero fazer.")
    return redirect(_voltar_consulta(request, c.de_id))


@login_required
def editar_item(request, item_id):
    item = _404(servicos.item_visivel, request.user, item_id)
    if not servicos.pode_editar_item(request.user, item):
        raise PermissionDenied
    # Voltar e Salvar levam ao mesmo lugar: de onde veio, senão o meu item, senão a página
    # pública (antes o ← ia sempre para a pública).
    meu = item.registros.filter(usuario=request.user).first()
    volta = reverse("editar_registro", args=[meu.id]) if meu else reverse("item", args=[item.id])
    inicial = {
        "titulo": item.titulo, "tipo": item.tipo, "ano": item.ano, "url": item.url,
        "autores": "\n".join(a.nome_citacao for a in item.lista_autores),
        "onde": item.onde.nome if item.onde else "",
        "onde_categoria": (item.onde.categoria if item.onde
                           else catalogo.categoria_padrao(item.tipo)),
        "editora": item.editora.nome if item.editora else "",
        "titulo_obra": item.titulo_obra, "volume": item.volume, "numero": item.numero,
        "paginas": item.paginas, "edicao": item.edicao,
        "isbn": item.isbn or "", "paginas_total": item.paginas_total, "grau": item.grau,
        "doi": item.doi or "",
    }
    form = ItemForm(request.POST or None, initial=inicial)
    form.fields["tipo"].choices = servicos.tipos_por_uso(request.user)
    if request.method == "POST" and form.is_valid():
        d = dict(form.cleaned_data)
        # Prática não tem autores (ADR 0110): o campo fica escondido e salvar os remove.
        d["autores"] = ([] if d["tipo"] == TipoItem.PRATICA
                        else catalogo.autores_de_texto(d["autores"]))
        try:
            salvo = servicos.editar_item(request.user, item.id, **d)
        except servicos.Invalido as e:
            form.add_error(None, str(e))
        else:
            # DOI novo (ADR 0125): diz o que o Crossref completou, ou que não achou o DOI.
            completados = getattr(salvo, "dados_do_crossref", False)
            if completados:
                messages.success(request, "Dados do item salvos. Pelo DOI, completei: "
                                          + ", ".join(completados) + ".")
            elif completados is None:
                messages.info(request, "Dados do item salvos. Não achei esse DOI no Crossref "
                                       "(ou estava sem conexão), então nada foi completado.")
            else:
                messages.success(request, "Dados do item salvos.")
            return _voltar(request, volta)
    usuarios = item.registros.exclude(usuario=request.user).count()
    return render(request, "tracker/editar_item.html",
                  {"form": form, "item": item, "outros": usuarios,
                   "meu_registro": meu, "volta": _destino_seguro(request) or volta,
                   "rotulos": ROTULOS_POR_TIPO, "categorias": CATEGORIA_POR_TIPO})


@requer_recurso("social")
@login_required
def pessoas(request):
    leitor = request.user if request.user.is_authenticated else None
    texto = request.GET.get("q", "")
    return render(request, "tracker/pessoas.html", {
        "pessoas": servicos.buscar_pessoas(leitor, texto),
        "texto": texto,
    })


@login_required
def conta(request):
    perfil = servicos.perfil_de(request.user)
    form = ContaForm(request.POST or None, initial={
        "nome": request.user.get_full_name() or request.user.username,
        "bio": perfil.bio,
        "interesses": perfil.interesses,
        "visibilidade_padrao": perfil.visibilidade_padrao,
        "avatar": perfil.avatar, "cor_avatar": perfil.cor_avatar,
        "constancia_para": perfil.constancia_para,
        "compartilhar_minutos": perfil.compartilhar_minutos,
    })
    if request.method == "POST" and form.is_valid():
        dados = dict(form.cleaned_data)
        if not settings.RECURSOS["social"]:  # sem social, os campos nem aparecem
            for campo in ("avatar", "cor_avatar", "constancia_para", "compartilhar_minutos"):
                dados.pop(campo)
        try:
            servicos.atualizar_conta(request.user, **dados)
        except servicos.Invalido as e:
            messages.error(request, str(e))
            return redirect("conta")
        messages.success(request, "Conta atualizada.")
        return redirect("conta")
    from . import avatares
    return render(request, "tracker/conta.html", {
        "form": form, "bichos": avatares.BICHOS, "cores": avatares.CORES,
        "perfil": perfil, "meu_autor": publicacoes.meu_autor(request.user),
        "aparelhos_com_aviso": request.user.assinaturas.count(),
        "aceite_termo": termo.aceite_atual(request.user)})


@require_POST
@requer_recurso("social")
@login_required
def propor_desafio(request, username):
    """Desafio da semana em dupla (ADR 0078)."""
    try:
        # "O que conta" vem como "", "tipo:livro" ou "item:<id do meu registro>"
        conta = request.POST.get("conta", "")
        tipo = conta.removeprefix("tipo:") if conta.startswith("tipo:") else ""
        registro = conta.removeprefix("item:") if conta.startswith("item:") else None
        desafios.propor(request.user, username, int(request.POST.get("dias", 0)),
                        registro, tipo)
        messages.success(request, "Convite enviado. O desafio começa quando for aceito.")
    except servicos.NaoEncontrado:
        raise Http404 from None
    except (servicos.Invalido, ValueError) as e:
        messages.error(request, str(e) if isinstance(e, servicos.Invalido) else "meta inválida")
    return _voltar(request, reverse("perfil", args=[username]))


@requer_recurso("social")
@login_required
def fazer_junto(request, registro_id):
    """Propor um desafio por item a partir do próprio item (adendo à ADR 0078)."""
    registro = get_object_or_404(Registro.objects.select_related("item"),
                                 id=registro_id, usuario=request.user)
    if request.method == "POST":
        username = request.POST.get("amigo", "")
        try:
            desafios.propor(request.user, username, int(request.POST.get("dias", 0)), registro.id)
        except servicos.NaoEncontrado:
            raise Http404 from None
        except (servicos.Invalido, ValueError) as e:
            messages.error(request, str(e) if isinstance(e, servicos.Invalido) else "meta inválida")
            return redirect("fazer_junto", registro.id)
        messages.success(request, "Convite enviado. O desafio começa quando for aceito.")
        return redirect("editar_registro", registro.id)
    return render(request, "tracker/fazer_junto.html", {
        "registro": registro, "amigos": desafios.amigos_mutuos(request.user)})


@requer_recurso("social")
@login_required
def indicar(request, registro_id):
    """Indicar o item a amigos (ADR 0111): só o título, sem mensagem."""
    registro, opcoes = _404(indicacoes.opcoes, request.user, registro_id)
    if request.method == "POST":
        try:
            n = indicacoes.indicar(request.user, registro.id, request.POST.getlist("amigos"))
        except servicos.Invalido as e:
            messages.error(request, str(e))
            return redirect("indicar", registro.id)
        if n:
            messages.success(request, f"Indicação enviada a {n} amigo{'s' if n > 1 else ''}.")
        else:
            messages.info(request, "Quem você marcou já tinha recebido este item.")
        return redirect("editar_registro", registro.id)
    return render(request, "tracker/indicar.html", {
        "registro": registro, "opcoes": opcoes,
        "podem": [o for o in opcoes if not o.indicado_em]})


@require_POST
@requer_recurso("social")
@login_required
def retorno_visto(request, indicacao_id):
    """O "Ok" em "Ana quis estudar..., que você indicou" (ADR 0112)."""
    _404(indicacoes.retorno_visto, request.user, indicacao_id)
    return _voltar(request, reverse("inicio"))


@require_POST
@requer_recurso("social")
@login_required
def responder_indicacao(request, indicacao_id):
    quero = request.POST.get("quero") == "1"
    registro = _404(indicacoes.responder, request.user, indicacao_id, quero)
    if quero and registro:
        messages.success(request, f"“{registro.item.titulo}” está na sua biblioteca.")
    return _voltar(request, reverse("feed"))


@require_POST
@requer_recurso("social")
@login_required
def responder_desafio(request, desafio_id):
    try:
        d = desafios.responder(request.user, desafio_id, request.POST.get("aceitar") == "1",
                               request.POST.get("registro") or None,
                               adicionar=request.POST.get("adicionar") == "1")
    except Desafio.DoesNotExist:
        raise Http404 from None
    except servicos.Invalido as e:
        messages.error(request, str(e))
        return _voltar(request, reverse("feed"))
    if d.status == Desafio.Status.ATIVO:
        quando = ("já nesta semana" if d.inicio <= timezone.localdate()
                  else f"na segunda, {d.inicio:%d/%m}")
        messages.success(request, f"Desafio aceito: {d.dias} dias cada, começando {quando}.")
    return _voltar(request, reverse("feed"))


@require_POST
@requer_recurso("social")
@login_required
def encerrar_desafio(request, desafio_id):
    try:
        desafios.encerrar(request.user, desafio_id)
    except Desafio.DoesNotExist:
        raise Http404 from None
    messages.success(request, "Desafio encerrado.")
    return _voltar(request, reverse("feed"))


@requer_recurso("social")
@login_required
def feed(request):
    """Aba Amigos (ADR 0071): a semana de quem você segue; os itens públicos ficam embaixo."""
    sigo = request.user.seguindo.values("seguido_id")
    return render(request, "tracker/amigos.html", {
        # Quem segue você e você ainda não segue: dá para seguir de volta (adendo à ADR 0071)
        "seguir_de_volta": [s.seguidor for s in request.user.seguidores
                            .exclude(seguidor_id__in=sigo).select_related("seguidor__perfil")
                            .order_by("-criado_em")[:10]],
        "n_seguidores": request.user.seguidores.count(),
        "amigos": estudo.amigos(request.user),
        "desafios": desafios.andamentos(request.user),
        "indicacoes": indicacoes.recebidas(request.user),
        "retornos": indicacoes.retornos(request.user),
        "registros": servicos.feed(request.user, limite=20),
    })


@requer_recurso("social")
@login_required
def perfil(request, username):
    try:
        p = servicos.perfil_publico(username)
    except servicos.NaoEncontrado:
        raise Http404 from None
    grupos = [(rotulo, [r for r in p.registros if r.status == v]) for v, rotulo in Status.choices]
    autenticado = request.user.is_authenticated
    eh_eu = autenticado and request.user == p.usuario
    dados = servicos.perfil_de(p.usuario)
    # Constância (ADR 0070): só números, e só para quem a pessoa escolheu (ADR 0117): ela
    # mesma, os amigos (seguem um ao outro) ou todos com login.
    ve = servicos.ve_constancia(request.user, p.usuario)
    constancia = estudo.constancia(p.usuario) if ve else None
    # Página do amigo (ADR 0076): primeiro como vai a semana, depois o que está estudando.
    semana = semana_meta = None
    habitos = []
    if constancia:
        semana, semana_meta = estudo.semana_de(p.usuario)
        com_meta = [r for r in p.registros if r.meta_semanal and r.status == Status.ESTUDANDO]
        da_semana = estudo.semanas(com_meta)
        habitos = [(r, da_semana[r.id]) for r in com_meta]
    em_comum = []
    if (request.user.is_authenticated and request.user != p.usuario
            and servicos.segue(request.user, p.usuario)
            and servicos.segue(p.usuario, request.user)):
        em_comum = desafios.em_comum(request.user, p.usuario)
    comparacao = (estudo.comparacao(request.user, p.usuario)
                  if constancia and request.user.is_authenticated else None)
    ids_habitos = {r.id for r, _ in habitos}
    estudando = [r for r in p.registros if r.status == Status.ESTUDANDO and r.id not in ids_habitos]
    grupos = [(rotulo, regs) for rotulo, regs in grupos if rotulo != Status.ESTUDANDO.label]
    return render(
        request,
        "tracker/perfil.html",
        {
            "perfil": p,
            "grupos": grupos,
            "eh_eu": eh_eu,
            "sigo": autenticado and servicos.segue(request.user, p.usuario),
            "colecoes": colecoes.colecoes_publicas_de(p.usuario),
            "bio": dados.bio,
            "interesses": [i for i in dados.interesses.split(", ") if i],
            "dados": dados,
            "publicacoes": publicacoes.publicacoes(
                p.usuario, request.user if request.user.is_authenticated else None),
            "autor_ligado": publicacoes.meu_autor(p.usuario),
            "constancia": constancia,
            "n_concluidos_publicos": sum(1 for r in p.registros if r.status == Status.CONCLUIDO),
            "semana": semana,
            "semana_meta": semana_meta,
            "comparacao": comparacao,
            "desafios_com": (desafios.andamentos(request.user, com=p.usuario)
                             if request.user.is_authenticated and not eh_eu else []),
            "itens_desafio": (desafios.itens_recentes(request.user)
                              if request.user.is_authenticated and not eh_eu else []),
            "tipos_desafio": desafios.TIPOS,
            "em_comum": em_comum,
            "compartilho_minutos": (request.user.is_authenticated
                                    and servicos.perfil_de(request.user).compartilhar_minutos),
            "mutuos": (request.user.is_authenticated and not eh_eu
                       and servicos.segue(request.user, p.usuario)
                       and servicos.segue(p.usuario, request.user)),
            "habitos": habitos,
            "estudando": estudando,
        },
    )


@requer_recurso("social")
@login_required
def conexoes(request, username, lista):
    """Quem segue alguém, ou quem essa pessoa segue (ADR 0070)."""
    try:
        p = servicos.perfil_publico(username)
        pessoas = (servicos.seguidores_de(username) if lista == "seguidores"
                   else servicos.seguidos_por(username))
    except servicos.NaoEncontrado:
        raise Http404 from None
    meus = set()
    if request.user.is_authenticated:
        meus = set(request.user.seguindo.values_list("seguido_id", flat=True))
    return render(request, "tracker/conexoes.html", {
        "perfil": p, "lista": lista, "pessoas": pessoas, "meus": meus})


@requer_recurso("social")
@login_required
@require_POST
def seguir(request, username):
    try:
        if request.POST.get("acao") == "deixar":
            servicos.deixar_de_seguir(request.user, username)
        else:
            servicos.seguir(request.user, username)
    except servicos.NaoEncontrado:
        raise Http404 from None
    except servicos.Invalido as e:
        messages.error(request, str(e))
    return _voltar(request, reverse("perfil", args=[username]))


# --- Coleções ---------------------------------------------------------------


def _destino_seguro(request) -> str | None:
    """O `next` pedido, só se for um caminho deste site (evita open redirect)."""
    destino = request.POST.get("next") or request.GET.get("next")
    if destino and url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
        return destino
    return None


def _voltar(request, padrao):
    return redirect(_destino_seguro(request) or padrao)


def _404(funcao, *args, **kwargs):
    try:
        return funcao(*args, **kwargs)
    except servicos.NaoEncontrado:
        raise Http404 from None


COMPACTA_A_PARTIR = 8


@login_required
@guardar_offline
def lista_colecoes(request):
    form = ColecaoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        c = colecoes.criar_colecao(request.user, **form.cleaned_data)
        messages.success(request, f"Coleção “{c.nome}” criada.")
        return redirect("colecao", c.id)
    minhas = list(colecoes.minhas_colecoes(request.user))
    # Com muitas coleções, prateleiras de capas deixariam a página longa demais: a partir de
    # COMPACTA_A_PARTIR, cada coleção vira uma linha com lombadas e barra dividida (ADR 0085).
    compacta = len(minhas) >= COMPACTA_A_PARTIR
    lista = [colecoes.resumo(c, capas=5 if compacta else 10) for c in minhas]
    soltos = servicos.sem_colecao(
        Registro.objects.filter(usuario=request.user, arquivado=False)
    ).select_related("item").order_by("-atualizado_em")
    return render(request, "tracker/colecoes.html", {
        "lista": lista, "form": form, "soltos": list(soltos[:12]), "n_soltos": soltos.count(),
        "sem_colecao": servicos.SEM_COLECAO, "compacta": compacta})


@vitrine
def detalhe_colecao(request, colecao_id):
    leitor = request.user if request.user.is_authenticated else None
    c = _404(colecoes.colecao_visivel, leitor, colecao_id)
    entradas = colecoes.entradas_visiveis(c, leitor)
    eh_dono = leitor == c.usuario
    # Arquivados ficam escondidos (ADR 0057); o dono pode mostrar com ?arquivados=1.
    n_arquivados = entradas.filter(registro__arquivado=True).count() if eh_dono else 0
    com_arquivados = eh_dono and request.GET.get("arquivados") == "1"
    if not com_arquivados:
        entradas = entradas.filter(registro__arquivado=False)
    grupos = colecoes.agrupar(c, entradas, incluir_vazias=eh_dono)
    numero = 0
    for g in grupos:
        for e in g.entradas:
            numero += 1
            e.numero = numero  # numeração contínua da trilha, atravessando as seções
            e.form = EntradaForm(instance=e, prefix=f"e{e.id}") if eh_dono else None
            e.form_topicos = (TopicosForm(registro=e.registro, auto_id=f"tp{e.id}_%s")
                              if eh_dono else None)
    pedida = request.GET.get("visao")
    if eh_dono:
        visao = servicos.visao(leitor, f"colecao:{c.id}", pedida)
    else:
        visao = pedida if pedida in servicos.VISOES else "cards"
    colunas = None
    if visao == "kanban":
        todas = [e for g in grupos for e in g.entradas]
        colunas = [(v, r, [e for e in todas if e.registro.status == v])
                   for v, r in Status.choices]
    contexto = {
        "visao": visao,
        "colunas": colunas,
        "colecao": c,
        "eh_dono": eh_dono,
        "progresso": colecoes.progresso(entradas),
        "resumo": colecoes.resumo(c, leitor=leitor),
        "tem_referencias": entradas.filter(registro__item__tipo__in=colecoes.TIPOS_BIBTEX).exists(),
        "n_arquivados": n_arquivados,
        "com_arquivados": com_arquivados,
        "vazia": not entradas.exists(),
        "grupos": grupos,
        "tem_secoes": c.secoes.exists(),
        "hoje": timezone.localdate(),
    }
    if eh_dono:
        contexto["disponiveis"] = colecoes.registros_fora_da_colecao(leitor, c)
        novo = _com_tipos(AdicionarForm(
            initial={"doi_ou_url": request.GET.get("doi_ou_url", "")[:1000]}), leitor)
        novo.fields["doi_ou_url"].widget.attrs.pop("autofocus", None)
        contexto["novo_item_form"] = novo
        contexto["atalhos"] = servicos.atalhos_novo(leitor)
    return render(request, "tracker/colecao.html", contexto)


@login_required
def editar_colecao(request, colecao_id):
    c = _404(colecoes.minha_colecao, request.user, colecao_id)
    form = ColecaoForm(request.POST or None, instance=c)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Coleção salva.")
        return redirect("colecao", c.id)
    return render(request, "tracker/editar_colecao.html", {"form": form, "colecao": c})


@login_required
@require_POST
def excluir_colecao(request, colecao_id):
    _404(colecoes.excluir_colecao, request.user, colecao_id)
    messages.success(request, "Coleção excluída. Os itens continuam na sua lista.")
    return redirect("colecoes")


@login_required
@require_POST
def adicionar_a_colecao(request, colecao_id):
    try:
        registro_id = int(request.POST.get("registro_id", ""))
    except ValueError:
        messages.error(request, "Escolha um item.")
        return _voltar(request, reverse("colecao", args=[colecao_id]))
    secao_id = request.POST.get("secao_id") or None
    _404(colecoes.adicionar_a_colecao, request.user, colecao_id, registro_id,
         request.POST.get("nota", ""), int(secao_id) if secao_id else None)
    messages.success(request, "Adicionado à coleção.")
    return _voltar(request, reverse("colecao", args=[colecao_id]))


@login_required
@require_POST
def registro_para_colecao(request, registro_id):
    try:
        colecao_id = int(request.POST.get("colecao_id", ""))
    except ValueError:
        raise Http404 from None
    c = _404(colecoes.minha_colecao, request.user, colecao_id)
    _404(colecoes.adicionar_a_colecao, request.user, c.id, registro_id)
    messages.success(request, f"Adicionado a “{c.nome}”.")
    return redirect("editar_registro", registro_id)


@login_required
@require_POST
def editar_entrada(request, entrada_id):
    e = _404(colecoes._minha_entrada, request.user, entrada_id)
    form = EntradaForm(request.POST, instance=e, prefix=f"e{e.id}")
    if form.is_valid():
        d = form.cleaned_data
        colecoes.atualizar_entrada(request.user, e.id, nota=d["nota"])
        colecoes.mudar_secao(request.user, e.id, d["secao"].id if d["secao"] else None)
        messages.success(request, "Entrada salva.")
    return redirect(reverse("colecao", args=[e.colecao_id]) + f"#entrada-{e.id}")


@login_required
@require_POST
def mover_entrada(request, entrada_id):
    passo = -1 if request.POST.get("direcao") == "subir" else 1
    c = _404(colecoes.mover_entrada, request.user, entrada_id, passo)
    return redirect(reverse("colecao", args=[c.id]) + f"#entrada-{entrada_id}")


@login_required
@require_POST
def remover_entrada(request, entrada_id):
    c = _404(colecoes.remover_entrada, request.user, entrada_id)
    messages.success(request, "Removido da coleção (continua na sua lista).")
    return redirect("colecao", c.id)


def _data_do_marco(texto: str) -> date | None:
    """A data do formulário da seção (ADR 0127): vazia é "sem data"."""
    if not texto.strip():
        return None
    try:
        return date.fromisoformat(texto.strip())
    except ValueError:
        raise servicos.Invalido("data inválida") from None


@login_required
@require_POST
def criar_secao(request, colecao_id):
    try:
        _404(colecoes.criar_secao, request.user, colecao_id, request.POST.get("nome", ""),
             _data_do_marco(request.POST.get("ate", "")))
    except servicos.Invalido as e:
        messages.error(request, str(e))
    return redirect("colecao", colecao_id)


@login_required
@require_POST
def editar_secao(request, secao_id):
    acao = request.POST.get("acao")
    try:
        if acao == "excluir":
            c = _404(colecoes.excluir_secao, request.user, secao_id)
            messages.success(request, "Seção excluída; os itens foram para “sem seção”.")
        elif acao in ("subir", "descer"):
            c = _404(colecoes.mover_secao, request.user, secao_id, -1 if acao == "subir" else 1)
        elif acao in ("datar", "tirar_data"):
            ate = _data_do_marco(request.POST.get("ate", "")) if acao == "datar" else None
            c = _404(colecoes.datar_secao, request.user, secao_id, ate).colecao
        else:
            c = _404(colecoes.renomear_secao, request.user, secao_id,
                     request.POST.get("nome", "")).colecao
    except servicos.Invalido as e:
        messages.error(request, str(e))
        c = _404(colecoes._minha_secao, request.user, secao_id).colecao
    return redirect(reverse("colecao", args=[c.id]) + f"#secao-{secao_id}")


@vitrine
def bibtex_colecao(request, colecao_id):
    leitor = request.user if request.user.is_authenticated else None
    c = _404(colecoes.colecao_visivel, leitor, colecao_id)
    resposta = HttpResponse(colecoes.bibtex(c, leitor), content_type="text/plain; charset=utf-8")
    resposta["Content-Disposition"] = f'attachment; filename="colecao-{c.id}.bib"'
    return resposta


# --- Estudo: sessões, cronômetro, progresso ---------------------------------


@login_required
def exportar_sessoes_csv(request):
    """Sessões no formato do Toggl Track (também aceito por Clockify e Kimai)."""
    resposta = HttpResponse(exportar_sessoes.csv_toggl(request.user),
                            content_type="text/csv; charset=utf-8")
    nome = f"sessoes-cotidia-{timezone.localdate():%Y-%m-%d}.csv"
    resposta["Content-Disposition"] = content_disposition_header(True, nome)
    return resposta


@login_required
def exportar_sessoes_ics(request):
    """Sessões como eventos de calendário (Google Agenda, Outlook…)."""
    resposta = HttpResponse(exportar_sessoes.ics(request.user),
                            content_type="text/calendar; charset=utf-8")
    resposta["Content-Disposition"] = content_disposition_header(True, "estudo.ics")
    return resposta


def _inteiro_ou_none(valor):
    valor = (valor or "").strip()
    return int(valor) if valor else None


@login_required
@require_POST
def progresso_do_item(request, registro_id):
    """Medida, onde estou e total, na aba Estudo, junto da barra de progresso."""
    _meu_registro_ou_404(request, registro_id)
    try:
        servicos.atualizar_registro(
            request.user, registro_id,
            medida=request.POST.get("medida", ""),
            posicao=_inteiro_ou_none(request.POST.get("posicao")),
            total=_inteiro_ou_none(request.POST.get("total")),
        )
    except ValueError:
        messages.error(request, "Use números inteiros.")
    except servicos.Invalido as e:
        messages.error(request, f"Progresso não salvo: {e}.")
    else:
        messages.success(request, "Progresso atualizado.")
    return redirect("editar_registro", registro_id)


@login_required
@require_POST
def buscar_capa_oficial(request, registro_id):
    """Busca de novo a capa oficial pelo ISBN (ADR 0044, 0100): para o ISBN corrigido depois
    ou a Open Library que estava fora do ar no cadastro."""
    from . import capas

    registro = _meu_registro_ou_404(request, registro_id)
    if capas.buscar_capa_oficial(registro.item):
        messages.success(request, "Capa oficial aplicada.")
    else:
        messages.info(request, "Não achamos capa oficial para este ISBN.")
    return redirect("editar_registro", registro_id)


def _servir_capa(arquivo):
    from django.http import FileResponse

    try:
        resp = FileResponse(arquivo.open("rb"), content_type="image/webp")
    except (FileNotFoundError, ValueError):
        raise Http404 from None
    resp["Cache-Control"] = "private, max-age=31536000, immutable"  # o nome muda com a imagem
    return resp


@login_required
def capa_pessoal(request, registro_id):
    """Uma capa importada é sempre privada, mesmo quando o registro é público."""
    r = _404(servicos.meu_registro, request.user, registro_id)
    if not r.capa_pessoal:
        raise Http404
    resposta = HttpResponse(bytes(r.capa_pessoal), content_type="image/webp")
    resposta["Cache-Control"] = "private, no-store"
    return resposta


@login_required
def capa_item(request, item_id):
    """Capa oficial do catálogo: qualquer pessoa logada, se pode ver o item (ADR 0096)."""
    item = _404(servicos.item_visivel, request.user, item_id)
    if not item.capa:
        raise Http404
    return _servir_capa(item.capa)


@login_required
@require_POST
def meta_do_habito(request, registro_id):
    """Define ou tira a meta do hábito (dias por semana), na aba Estudo do item."""
    _meu_registro_ou_404(request, registro_id)
    valor = request.POST.get("meta_semanal") or ""
    automatico = request.headers.get("X-Salvamento") == "automatico"  # fim da revisão (ADR 0131)
    try:
        meta = int(valor) if valor else None
        servicos.atualizar_registro(request.user, registro_id, meta_semanal=meta)
    except (ValueError, servicos.Invalido):
        if automatico:
            return JsonResponse({"ok": False}, status=400)
        messages.error(request, "Escolha de 1 a 7 dias por semana.")
    else:
        if automatico:
            return JsonResponse({"ok": True, "meta": meta})
        messages.success(request, ("Meta: todo dia." if meta == 7 else f"Meta: {meta}× por semana.")
                         if meta else "Meta do hábito removida.")
    return redirect("editar_registro", registro_id)


@login_required
@require_POST
def meta_de_prazo(request, registro_id):
    """Define ou tira a meta "terminar até" do item (ADR 0107)."""
    _meu_registro_ou_404(request, registro_id)
    valor = request.POST.get("terminar_ate") or ""
    try:
        data = date.fromisoformat(valor) if valor else None
        servicos.atualizar_registro(request.user, registro_id, terminar_ate=data)
    except ValueError:
        messages.error(request, "Data inválida.")
    except servicos.Invalido as e:
        messages.error(request, f"Não deu para salvar: {e}.")
    else:
        messages.success(request, f"Meta: terminar até {data:%d/%m/%Y}." if data
                         else "Meta de prazo removida.")
    return redirect("editar_registro", registro_id)


@login_required
@require_POST
def feito_hoje(request, registro_id):
    """"✓ feito": registra uma sessão de hoje sem cronômetro (lista Hoje, em Itens)."""
    try:
        minutos = int(request.POST.get("minutos") or 0)
        estudo.registrar_sessao(request.user, registro_id, minutos)
    except servicos.NaoEncontrado:
        raise Http404 from None
    except ValueError:
        messages.error(request, "Informe os minutos (1 a 720).")
    except servicos.Invalido as e:
        messages.error(request, str(e)[:1].upper() + str(e)[1:] + ".")
    else:
        messages.success(request, f"✓ {estudo.horas(minutos)} registrados hoje.")
    destino = request.POST.get("next") or ""
    if not url_has_allowed_host_and_scheme(destino, {request.get_host()}):
        destino = reverse("meus_itens")
    return redirect(destino)


@login_required
@require_POST
def lancar_sessao(request, registro_id):
    form = SessaoForm(request.POST)
    if form.is_valid():
        d = form.cleaned_data
        try:
            estudo.registrar_sessao(request.user, registro_id, d["minutos"], d["data"], d["nota"],
                                    posicao=d["posicao"])
            messages.success(request, f"{estudo.horas(d['minutos'])} registrados.")
        except servicos.NaoEncontrado:
            raise Http404 from None
        except servicos.Invalido as e:
            messages.error(request, str(e))
    else:
        messages.error(request, "Informe os minutos (1 a 720).")
    return redirect("editar_registro", registro_id)


@login_required
def lancar_sessao_geral(request):
    """Lançar uma sessão já feita, escolhendo o item (o + do Progresso, ADR 0064).
    Ex.: "fiz 30 min de Busuu ontem e esqueci de marcar"."""
    hoje = timezone.localdate()
    ultimas = dict(Sessao.objects.filter(usuario=request.user).values("registro_id")
                   .annotate(u=Max("data")).values_list("registro_id", "u"))
    # A "Revisão de cartões" não se lança à mão: o tempo vem da tela Revisar (ADR 0131).
    from .revisao import registro_da_revisao

    pratica = registro_da_revisao(request.user)
    registros = sorted(
        request.user.registros.filter(arquivado=False).exclude(status=Status.CONCLUIDO)
        .exclude(id=pratica.id if pratica else None).select_related("item"),
        key=lambda r: (r.status != Status.ESTUDANDO, -(ultimas.get(r.id) or date.min).toordinal(),
                       r.item.titulo.lower()))
    erro = None
    if request.method == "POST":
        try:
            rid = int(request.POST.get("registro") or 0)
            minutos = int(request.POST.get("minutos") or 0)
            dia = date.fromisoformat(request.POST.get("data") or hoje.isoformat())
            if dia > hoje:
                raise servicos.Invalido("o dia não pode ser no futuro")
            pos = request.POST.get("posicao") or None
            s = estudo.registrar_sessao(request.user, rid, minutos, dia,
                                        request.POST.get("nota", "").strip(),
                                        int(pos) if pos else None)
            messages.success(request, f"{estudo.horas(s.minutos)} em “{s.registro.item.titulo}”"
                                      f" lançados.")
            return redirect(_voltar_para(request, reverse("sessoes")))
        except ValueError:
            erro = "Confira o item, os minutos e o dia."
        except servicos.NaoEncontrado:
            erro = "Escolha um item."
        except servicos.Invalido as e:
            erro = str(e)
    return render(request, "tracker/lancar_sessao.html", {
        "registros": registros, "erro": erro, "hoje": hoje,
        "ontem": hoje - timedelta(days=1), "voltar": _voltar_para(request, reverse("sessoes")),
    })


PERIODOS_SESSOES = {"semana": 7, "mes": 31, "tres": 92}


@login_required
def sessoes(request):
    """Timesheet: o que estudei, dia a dia (Progresso → Sessões)."""
    periodo = request.GET.get("periodo") if request.GET.get("periodo") in PERIODOS_SESSOES \
        else "semana"
    hoje = timezone.localdate()
    desde = hoje - timedelta(days=PERIODOS_SESSOES[periodo] - 1)
    qs = (Sessao.objects.filter(usuario=request.user, data__gte=desde)
          .select_related("registro__item").order_by("-data", "-inicio", "-id"))
    item = None
    if request.GET.get("item"):
        item = _404(servicos.meu_registro, request.user, int(request.GET["item"])
                    if request.GET["item"].isdigit() else 0)
        qs = qs.filter(registro=item)
    dias: dict = {}
    for s in qs:
        dias.setdefault(s.data, []).append(s)
    grupos = [(d, ss, sum(x.minutos for x in ss)) for d, ss in dias.items()]
    return render(request, "tracker/sessoes.html", {
        "grupos": grupos, "periodo": periodo, "item": item, "hoje": hoje,
        "total": sum(t for _, _, t in grupos),
    })


@login_required
def diario_do_item(request, registro_id):
    """Página de leitura das anotações de um item: linha do tempo ou só trechos/ideias/dúvidas."""
    registro = _404(servicos.meu_registro, request.user, registro_id)
    entradas = diario.do_registro(registro)
    filtro = diario.TIPOS.get(request.GET.get("ver", ""))
    contexto = {"registro": registro, "entradas": entradas, "filtro": filtro,
                "contagem": diario.contagem(entradas), "rotulos": diario.ROTULOS}
    if filtro:
        contexto["blocos"] = [(e.sessao, b) for e in reversed(entradas) for b in e.blocos
                              if b.tipo == filtro]
    else:
        meses: dict[tuple[int, int], list] = {}
        for e in reversed(entradas):
            meses.setdefault((e.sessao.data.year, e.sessao.data.month), []).append(e)
        contexto["meses"] = [(date(a, m, 1), es) for (a, m), es in meses.items()]
    return render(request, "tracker/diario.html", contexto)


@login_required
def diario_md(request, registro_id):
    registro = _404(servicos.meu_registro, request.user, registro_id)
    texto = diario.markdown(registro, diario.do_registro(registro))
    resposta = HttpResponse(texto, content_type="text/markdown; charset=utf-8")
    nome = f"diario-{slugify(registro.item.titulo)[:60] or 'item'}.md"
    resposta["Content-Disposition"] = content_disposition_header(True, nome)
    return resposta


@login_required
def editar_sessao(request, sessao_id):
    s = Sessao.objects.select_related("registro__item").filter(
        id=sessao_id, usuario=request.user).first()
    if not s:
        raise Http404
    erro = None
    # Volta para onde veio (Caderno, Sessões); sem `next`, para o item (ADR 0061).
    voltar = _voltar_para(request, reverse("editar_registro", args=[s.registro_id]))
    if request.method == "POST":
        try:
            dia = date.fromisoformat(request.POST.get("data", ""))
            posicao = int(request.POST["posicao"]) if request.POST.get("posicao") else None
            estudo.editar_sessao(request.user, s.id, int(request.POST.get("minutos") or 0), dia,
                                 request.POST.get("nota", ""), posicao)
        except ValueError:
            erro = "Confira a data e os minutos."
        except servicos.Invalido as e:
            erro = str(e)
        else:
            messages.success(request, "Sessão atualizada.")
            return redirect(voltar)
    return render(request, "tracker/editar_sessao.html", {"s": s, "erro": erro, "voltar": voltar})


@login_required
@require_POST
def remover_sessao(request, sessao_id):
    _404(estudo.remover_sessao, request.user, sessao_id)
    return _voltar(request, reverse("progresso"))


@login_required
@require_POST
def iniciar_cronometro(request, registro_id):
    # A "Revisão de cartões" conta o tempo na tela Revisar (ADR 0131): começar leva para lá,
    # em vez de abrir um cronômetro que contaria o mesmo tempo outra vez.
    if _eh_revisao(request.user, registro_id):
        return redirect("revisar_cartoes")
    request.session.pop("encerrando", None)
    _404(estudo.iniciar_cronometro, request.user, registro_id,
         foco=request.POST.get("foco") == "1")
    return _voltar(request, reverse("editar_registro", args=[registro_id]))


@login_required
@require_POST
def anotar_cronometro(request):
    c = estudo.anotar_cronometro(request.user, request.POST.get("nota", ""))
    if request.headers.get("X-Salvamento") == "automatico":
        return JsonResponse({"ok": bool(c)})
    return _voltar(request, reverse("progresso"))


@login_required
@require_POST
def pausar_cronometro(request):
    """Pausar, continuar, ou "Parar": congela o tempo e mostra o painel de encerrar
    (salvar, descartar ou continuar). Quem fecha o app ali deixa a sessão pausada."""
    acao = request.POST.get("acao")
    if acao == "mais_foco":
        estudo.mais_um_bloco(request.user)
        request.session.pop("encerrando", None)
    elif acao == "retomar":
        estudo.retomar_cronometro(request.user)
        request.session.pop("encerrando", None)
    else:
        estudo.pausar_cronometro(request.user)
        if acao == "encerrar":
            request.session["encerrando"] = True
            avisos.suprimir_pausa(request.user)  # quem tocou em Parar não está numa pausa
        else:
            request.session.pop("encerrando", None)
    return _voltar(request, reverse("progresso"))


@login_required
@require_POST
def parar_cronometro(request):
    request.session.pop("encerrando", None)
    if request.POST.get("acao") == "descartar":
        if estudo.descartar_cronometro(request.user):
            messages.info(request, "Sessão descartada; nada foi registrado.")
        return _voltar(request, reverse("progresso"))
    try:
        posicao = int(request.POST["posicao"]) if request.POST.get("posicao") else None
        minutos = int(request.POST["minutos"]) if request.POST.get("minutos") else None
        s = estudo.parar_cronometro(request.user, request.POST.get("nota", ""), posicao=posicao,
                                    minutos=minutos)
    except (ValueError, servicos.Invalido) as e:
        messages.error(request, f"Não foi possível parar: {e}")
        return _voltar(request, reverse("progresso"))
    if s:
        messages.success(
            request, f"Sessão de {estudo.horas(s.minutos)} em “{s.registro.item.titulo}”."
        )
    else:
        messages.info(request, "Cronômetro parado (menos de 1 minuto, nada registrado).")
    return _voltar(request, reverse("progresso"))


@login_required
@guardar_offline
def progresso(request):
    meta = estudo.meta_de(request.user)
    if request.method == "POST":
        # Meta da semana "Geral", de um tipo ou de uma coleção (ADR 0047).
        unidade = request.POST.get("unidade", "dias")
        try:
            numero = float(request.POST.get("valor", "").replace(",", "."))
            if unidade == "horas":
                tipo, valor = "minutos", round(numero * 60)
            else:
                tipo, valor = "dias", round(numero)
            estudo.definir_meta_recorte(request.user, request.POST.get("recorte", ""),
                                        tipo, valor)
            messages.success(request, "Meta salva.")
        except ValueError:
            messages.error(request, "Informe um número.")
        except servicos.Invalido as e:
            messages.error(request, f"Meta não salva: {e}.")
        return redirect(f"{reverse('progresso')}#metas")
    p = estudo.painel(request.user)
    hoje = timezone.localdate()
    try:
        ano = int(request.GET.get("ano", hoje.year))
    except ValueError:
        ano = hoje.year
    ano = min(max(ano, 2000), hoje.year)
    # Gráfico das semanas no topo, com filtro por tipo, coleção ou item (ADR 0046).
    ver = request.GET.get("ver", "")
    semanas, rotulo_ver, filtrado, com_meta = estudo.semanas_do_grafico(request.user, ver, hoje)
    maior = max([s.minutos for s in semanas] + [1])
    # Abas Semana · Ano · Sessões (ADR 0048); "?ano=" sozinho abre a de Ano.
    aba = request.GET.get("aba") or ("ano" if "ano" in request.GET else "semana")
    return render(request, "tracker/progresso.html", {
        "aba": "ano" if aba == "ano" else "semana",
        # painel da ofensiva: as últimas 16 semanas em quadrados (ADR 0081)
        "grade_recente": (estudo.calendario(request.user, hoje, dias=16 * 7)
                          if aba != "ano" else None),
        "ver": ver if filtrado else "",
        "com_meta": com_meta,
        "rotulo_ver": rotulo_ver,
        "opcoes_ver": estudo.opcoes_do_grafico(request.user, hoje),
        "esta_semana": semanas[-1],
        "media_semanas": _media_semanal(semanas[:-1]),
        "p": p,
        "meta": meta,
        "metas": estudo.metas_da_semana(request.user, hoje),
        "habitos": estudo.resumo_dos_habitos(request.user, hoje),
        "recortes_meta": estudo.recortes_para_meta(request.user),
        "max_metas": estudo.MAX_METAS_RECORTE,
        "calendario": estudo.calendario(request.user, hoje),
        "ano": estudo.ano_em_numeros(request.user, ano),
        "metas_ano": estudo.metas_do_ano(request.user, ano),
        "meta_anual_form": MetaAnualForm(initial={"ano": ano, "quantidade": 12}),
        "eh_ano_atual": ano == hoje.year,
        "barras": [(s, round(100 * s.minutos / maior)) for s in semanas],
        "maior_minutos": maior,
        # Sem nenhum minuto, o gráfico vazio com "máx. 1 min" vira uma frase (ADR 0113).
        "sem_estudo_12": not any(s.minutos for s in semanas),
        "maior_item": max([t for _, _, t in p.por_item] + [1]),
        "maior_topico": max([t for _, t in p.por_topico] + [1]),
    })



def _media_semanal(anteriores) -> int | None:
    """Média das semanas anteriores, a contar da primeira com estudo: quem começou há duas
    semanas não vê "média 0 min" por causa das semanas antes de começar."""
    for i, s in enumerate(anteriores):
        if s.minutos:
            resto = anteriores[i:]
            return round(sum(x.minutos for x in resto) / len(resto))
    return None


@login_required
@require_POST
def remover_sessoes_em_lote(request):
    """Apagar várias sessões (ADR 0055): primeiro mostra quais e o total; com
    `confirmar=1`, apaga. Só as da própria pessoa."""
    ids = [int(x) for x in request.POST.getlist("r")[:MAX_LOTE] if x.isdigit()]
    lista = list(Sessao.objects.filter(usuario=request.user, id__in=ids)
                 .select_related("registro__item").order_by("-data", "-id"))
    voltar = _voltar_para(request, reverse("sessoes"))
    if not lista:
        return redirect(voltar)
    if request.POST.get("confirmar") == "1":
        Sessao.objects.filter(usuario=request.user, id__in=[s.id for s in lista]).delete()
        n = len(lista)
        messages.success(request, f"{n} sess{'ão apagada' if n == 1 else 'ões apagadas'}.")
        return redirect(voltar)
    return render(request, "tracker/remover_sessoes.html", {
        "sessoes": lista, "minutos": sum(s.minutos for s in lista), "voltar": voltar})


@login_required
@require_POST
def remover_meta_recorte(request, meta_id):
    try:
        estudo.remover_meta_recorte(request.user, meta_id)
    except servicos.NaoEncontrado:
        raise Http404 from None
    messages.success(request, "Meta removida.")
    return redirect(f"{reverse('progresso')}#metas")


@login_required
@require_POST
def meta_anual(request):
    form = MetaAnualForm(request.POST)
    if form.is_valid():
        d = form.cleaned_data
        try:
            estudo.definir_meta_anual(request.user, d["ano"], d["quantidade"], d["tipo"])
            messages.success(request, "Meta do ano salva.")
        except servicos.Invalido as e:
            messages.error(request, str(e))
        return redirect(f"{reverse('progresso')}?aba=ano&ano={d['ano']}")
    messages.error(request, "Informe o ano e uma quantidade entre 1 e 1000.")
    return redirect("progresso")


@login_required
@require_POST
def remover_meta_anual(request, meta_id):
    _404(estudo.remover_meta_anual, request.user, meta_id)
    return redirect(f"{reverse('progresso')}?aba=ano")


# --- Kanban: mover cartões ----------------------------------------------------


def _resposta_movimento(request, padrao):
    """Arrastar (fetch) recebe 204; o formulário "mover para…" volta para a página."""
    if request.headers.get("X-Requested-With") == "fetch":
        return HttpResponse(status=204)
    return _voltar(request, padrao)


@login_required
@require_POST
def mudar_status(request, registro_id):
    novo = request.POST.get("status")
    if novo not in Status.values:
        return HttpResponse("estado inválido", status=400)
    _404(servicos.atualizar_registro, request.user, registro_id, status=novo)
    return _resposta_movimento(request, reverse("meus_itens"))



# --- Autores e veículos (ADR 0021) ------------------------------------------


@login_required
def sugestoes(request, tabela):
    """Sugestões para os campos de autor e de veículo, enquanto se digita."""
    texto = request.GET.get("q", "")[:100]
    if tabela == "autores":
        dados = catalogo.sugerir_autores(texto)
    elif tabela == "veiculos":
        dados = catalogo.sugerir_veiculos(texto, request.GET.get("categoria"))
    else:
        raise Http404
    return JsonResponse({"sugestoes": dados})


@vitrine
def pagina_autor(request, autor_id):
    autor = get_object_or_404(Autor, id=autor_id)
    leitor = request.user if request.user.is_authenticated else None
    # Autor só de obras que o leitor não vê: como se não existisse, para o nome não vazar
    # (avaliação de segurança de 25/12/2026).
    if not publicacoes.autor_visivel(leitor, autor):
        raise Http404
    v = servicos.vitrine(Item.objects.filter(autorias__autor=autor), leitor, autor=autor)
    dono = publicacoes.dono_do_autor(autor)
    # "Sou eu" (ADR 0090): só para quem ainda não está ligado a um autor, e autor livre.
    pode_ser_eu = (leitor is not None and dono is None
                   and publicacoes.meu_autor(leitor) is None)
    return render(request, "tracker/autor.html", {
        "autor": autor, "v": v, "dono": dono, "pode_ser_eu": pode_ser_eu})


@vitrine
def pagina_veiculo(request, veiculo_id):
    veiculo = get_object_or_404(Veiculo, id=veiculo_id)
    leitor = request.user if request.user.is_authenticated else None
    v = servicos.vitrine(Item.objects.filter(Q(onde=veiculo) | Q(editora=veiculo)), leitor)
    return render(request, "tracker/veiculo.html", {"veiculo": veiculo, "v": v})


# --- Exportação e importação (ADR 0018) --------------------------------------


def _baixar(conteudo, nome: str, tipo: str) -> HttpResponse:
    resposta = HttpResponse(conteudo, content_type=tipo)
    # filename* (RFC 6266) preserva acentos: "Web Semântica.md" não vira "Web .md".
    resposta["Content-Disposition"] = content_disposition_header(True, nome)
    return resposta


@login_required
def exportar(request):
    """Sem parâmetros, mostra a página de escolha; com `formato`, baixa o arquivo."""
    minhas = list(colecoes.minhas_colecoes(request.user).order_by("nome"))
    formato = request.GET.get("formato")
    if formato not in ("json", "zip", "md", "bibtex", "ris"):
        return render(request, "tracker/exportar.html", {"colecoes": minhas})
    if formato in ("bibtex", "ris"):  # sempre a biblioteca inteira (ADR 0121)
        hoje = f"{timezone.localdate():%Y-%m-%d}"
        if formato == "bibtex":
            return _baixar(referencias.bibtex(request.user),
                           f"biblioteca-{request.user.username}-{hoje}.bib",
                           "application/x-bibtex; charset=utf-8")
        return _baixar(referencias.ris(request.user),
                       f"biblioteca-{request.user.username}-{hoje}.ris",
                       "application/x-research-info-systems; charset=utf-8")
    tudo = request.GET.get("escopo", "tudo") == "tudo"
    pedidas = set(request.GET.getlist("colecao"))
    escolhidas = minhas if tudo else [c for c in minhas if str(c.id) in pedidas]
    if formato == "md" or not tudo:
        if not escolhidas:
            messages.error(request, "Escolha pelo menos uma coleção.")
            return redirect("exportar")
    hoje = f"{timezone.localdate():%Y-%m-%d}"
    if formato == "zip":
        try:
            dados_zip = backup_portatil.exportar(
                request.user, None if tudo else [c.id for c in escolhidas])
        except portabilidade.ArquivoInvalido as exc:
            messages.error(request, str(exc))
            return redirect("exportar")
        return _baixar(dados_zip, f"cotidia-{request.user.username}-{hoje}.zip", "application/zip")
    if formato == "json":
        ids = None if tudo else [c.id for c in escolhidas]
        return _baixar(portabilidade.exportar_texto(request.user, ids),
                       f"cotidia-{request.user.username}-{hoje}.json",
                       "application/json; charset=utf-8")
    if len(escolhidas) == 1:
        c = escolhidas[0]
        return _baixar(exportar_md.colecao_markdown(c, request.user),
                       exportar_md.nome_de_arquivo(c.nome, set()),
                       "text/markdown; charset=utf-8")
    return _baixar(exportar_md.colecoes_zip(escolhidas, request.user),
                   f"colecoes-{request.user.username}-{hoje}.zip", "application/zip")


@login_required
def levar_dados(request):
    """Como levar seus dados para outros apps (ADR 0121). Pede login: visitante não tem dados."""
    fim = termo.campos()["fim"] if settings.RECURSOS.get("termo") else None
    return render(request, "tracker/levar_dados.html", {"fim": fim})


@vitrine
def markdown_colecao(request, colecao_id):
    leitor = request.user if request.user.is_authenticated else None
    c = _404(colecoes.colecao_visivel, leitor, colecao_id)
    return _baixar(exportar_md.colecao_markdown(c, leitor),
                   exportar_md.nome_de_arquivo(c.nome, set()), "text/markdown; charset=utf-8")


_CHAVE_IMPORTACAO = "importacao_pendente"


@login_required
@require_POST
def importar(request):
    """Primeiro passo: lê o arquivo (backup do Cotidia ou de outro app, ADR 0132), mostra a
    prévia e guarda o arquivo na sessão."""
    arquivo = request.FILES.get("arquivo")
    manter = request.POST.get("manter_visibilidade") == "on"
    request.session.pop(_CHAVE_IMPORTACAO, None)
    try:
        if envios.grande_demais(request):
            raise portabilidade.ArquivoInvalido("o arquivo passa de 5 MB")
        if arquivo is None:
            raise portabilidade.ArquivoInvalido("escolha um arquivo")
        if arquivo.name.lower().endswith(".zip"):
            if arquivo.size > backup_portatil.LIMITE_ZIP:
                raise portabilidade.ArquivoInvalido("o backup ZIP passa de 8 MB")
            conteudo_zip = arquivo.read()
            resumo = backup_portatil.importar(
                request.user, conteudo_zip, confirmar=False, manter_visibilidade=manter)
            request.session[_CHAVE_IMPORTACAO] = {
                "zip": base64.b64encode(conteudo_zip).decode("ascii"), "manter": manter,
            }
            return render(request, "tracker/importar.html", {
                "resumo": resumo, "manter": manter, "formato": "json",
            })
        if arquivo.size > portabilidade.TAMANHO_MAXIMO:
            raise portabilidade.ArquivoInvalido("o arquivo passa de 5 MB")
        conteudo = importar_outros.decodificar(arquivo.read())
        formato, dados = importar_outros.ler(conteudo)
        manter = manter and formato == "json"
        resumo = portabilidade.importar(request.user, dados, manter_visibilidade=manter,
                                        confirmar=False)
    except portabilidade.ArquivoInvalido as e:
        messages.error(request, f"Não foi possível importar: {e}")
        return redirect("conta")
    request.session[_CHAVE_IMPORTACAO] = {"conteudo": conteudo, "manter": manter}
    return render(request, "tracker/importar.html", {
        "resumo": resumo, "manter": manter, "formato": formato,
        "nome_formato": importar_outros.NOMES[formato],
        "escolher_status": formato in importar_outros.SEM_STATUS and resumo.registros_novos,
        "status_opcoes": [(Status.QUERO_ESTUDAR, Status.QUERO_ESTUDAR.label),
                          (Status.ESTUDANDO, Status.ESTUDANDO.label),
                          (Status.CONCLUIDO, Status.CONCLUIDO.label)],
        "origem": dados.get("usuario", "") if formato == "json" else ""})


@login_required
@require_POST
def confirmar_importacao(request):
    pendente = request.session.pop(_CHAVE_IMPORTACAO, None)
    if not pendente:
        messages.error(request, "Nada para importar. Envie o arquivo de novo.")
        return redirect("conta")
    try:
        if "zip" in pendente:
            resumo = backup_portatil.importar(
                request.user, base64.b64decode(pendente["zip"]),
                manter_visibilidade=pendente["manter"])
            messages.success(request, f"Backup importado: {resumo.registros_novos} itens novos, "
                                      f"{resumo.capas_novas} capas pessoais novas.")
            return redirect("meus_itens")
        formato, dados = importar_outros.ler(pendente["conteudo"])
        if formato in importar_outros.SEM_STATUS:
            dados = importar_outros.com_status(dados, request.POST.get("status", ""))
        resumo = portabilidade.importar(request.user, dados,
                                        manter_visibilidade=pendente["manter"])
    except portabilidade.ArquivoInvalido as e:
        messages.error(request, f"Não foi possível importar: {e}")
        return redirect("conta")
    if formato == "json":
        messages.success(request, f"Importação concluída: {resumo.registros_novos} itens, "
                                  f"{resumo.colecoes_novas} coleções e {resumo.sessoes_novas} "
                                  f"sessões novas e {resumo.anotacoes_novas} "
                                  "anotações livres novas.")
        return redirect("meus_itens")
    if formato == "anki":
        messages.success(request, f"Importação concluída: {resumo.cartoes_novos} "
                                  f"cartão novo." if resumo.cartoes_novos == 1 else
                         f"Importação concluída: {resumo.cartoes_novos} cartões novos.")
        return redirect("cartoes")
    messages.success(request, f"Importação concluída: {resumo.registros_novos} "
                              f"{'item novo' if resumo.registros_novos == 1 else 'itens novos'} "
                              "na sua lista, todos privados.")
    return redirect("meus_itens")
