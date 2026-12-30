"""Regras de negócio e autorização.

As páginas web passam por aqui. A autorização mora nesta camada,
e não nas views, para que nenhuma interface consiga contorná-la.

Regra principal: um registro privado nunca aparece para outra pessoa. Quando alguém
pede um registro que não é seu, respondemos "não encontrado", para não revelar
que ele existe.
"""

from dataclasses import dataclass, field
from datetime import date

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import (
    Avg,
    Case,
    Count,
    F,
    IntegerField,
    Max,
    Min,
    Q,
    QuerySet,
    Sum,
    Value,
    When,
)
from django.db.models.functions import Coalesce
from django.utils import timezone

from . import catalogo, citacoes, crossref, oembed, papeis, recursos
from . import isbn as isbn_mod
from .models import (
    Autor,
    EtapaProducao,
    Indicacao,
    Item,
    Medida,
    Perfil,
    Registro,
    Seguir,
    Status,
    TipoItem,
    TipoMeta,
    Topico,
    Visibilidade,
)

User = get_user_model()

# --- Erros de domínio (cada interface traduz para o seu formato) -----------


class ErroDominio(Exception):
    pass


class NaoEncontrado(ErroDominio):
    pass


class Invalido(ErroDominio):
    pass


class Proibido(ErroDominio):
    pass


# --- Catálogo ---------------------------------------------------------------


def _validar_url(url: str) -> None:
    # Só http(s): uma URL "javascript:..." viraria XSS no link da página pública.
    if url and not url.lower().startswith(("http://", "https://")):
        raise Invalido("informe um DOI ou uma URL http(s)")


def obter_ou_criar_item(
    usuario, doi_ou_url: str, titulo: str = "", tipo: str | None = None,
    autores: list[str] | None = None,
) -> tuple[Item, bool]:
    """Reaproveita o item com o mesmo DOI (ou URL); senão cria, com metadados do Crossref
    (por DOI) ou do link (plataforma detectada; título e canal de vídeos do YouTube).
    Sem DOI nem URL, basta o título (um livro impresso, uma aula presencial)."""
    if not doi_ou_url or not doi_ou_url.strip():
        if not titulo.strip():
            raise Invalido("informe um DOI, uma URL ou pelo menos o título")
        item = Item.objects.create(titulo=titulo.strip(), tipo=tipo or TipoItem.OUTRO,
                                   criado_por=usuario)
        catalogo.definir_autores(usuario, item, autores or [])
        return item, True
    codigo_isbn = isbn_mod.normalizar_isbn(doi_ou_url)
    if codigo_isbn:
        return _item_por_isbn(usuario, codigo_isbn, titulo, tipo, autores)
    doi = crossref.normalizar_doi(doi_ou_url)
    if doi:
        existente = Item.objects.filter(doi=doi).first()
        if existente:
            return existente, False
    else:
        _validar_url(doi_ou_url.strip())
        existente = Item.objects.filter(doi__isnull=True, url=doi_ou_url.strip()).first()
        if existente:
            return existente, False
    meta = crossref.buscar_metadados(doi) if doi else None
    url = (meta.url if meta else f"https://doi.org/{doi}") if doi else doi_ou_url.strip()
    _validar_url(url)
    video = None if (doi or titulo.strip()) else oembed.buscar_video(url)
    titulo_final = (titulo.strip() or (meta.titulo if meta else "")
                    or (video.titulo if video else ""))
    if not titulo_final:
        if doi:
            raise Invalido(f"Não encontrei o DOI {doi} no Crossref (DOI errado ou sem "
                           "conexão). Confira o DOI ou informe o título à mão.")
        raise Invalido("informe o título (não foi possível obtê-lo pelo link)")
    tipo_final = tipo or (meta.tipo if meta else (
        (video.tipo if video else None) or oembed.tipo_por_url(url) or TipoItem.OUTRO))
    item = Item(
        titulo=titulo_final, tipo=tipo_final, ano=meta.ano if meta else None,
        doi=doi, url=url, criado_por=usuario,
    )
    if meta:
        item.onde = catalogo.obter_ou_criar_veiculo(
            usuario, meta.onde, meta.onde_categoria or catalogo.categoria_padrao(tipo_final))
        item.editora = catalogo.obter_ou_criar_veiculo(usuario, meta.editora, "editora")
        if tipo_final == TipoItem.LIVRO and item.onde is None:
            item.onde, item.editora = item.editora, None
        item.titulo_obra, item.volume = meta.titulo_obra[:500], meta.volume[:30]
        item.numero, item.paginas = meta.numero[:30], meta.paginas[:30]
        item.edicao = meta.edicao[:30]
    else:
        plataforma = catalogo.detectar_plataforma(url)
        if plataforma:
            item.onde = catalogo.obter_ou_criar_veiculo(usuario, plataforma, "plataforma")
    item.save()
    if meta:  # a lista de referências do artigo, quando a editora depositou (ADR 0126)
        citacoes.guardar_do_crossref(item, meta)
    if autores:
        catalogo.definir_autores(usuario, item, autores)
    elif meta:
        catalogo.definir_autores(usuario, item, meta.autores)
    elif video and video.canal:
        catalogo.definir_autores(usuario, item, [("", video.canal)])
    return item, True


def _item_por_isbn(usuario, codigo: str, titulo: str, tipo: str | None,
                   autores: list[str] | None) -> tuple[Item, bool]:
    """Livro pelo ISBN (ADR 0025): Open Library/Google Books trazem título, autores,
    editora, ano e número de páginas, que vira a sugestão de total do progresso."""
    existente = Item.objects.filter(isbn=codigo).first()
    if existente:
        return existente, False
    livro = isbn_mod.buscar_isbn(codigo)
    titulo_final = titulo.strip() or (livro.titulo if livro else "")
    if not titulo_final:
        raise Invalido(f"Não encontrei o ISBN {codigo} na Open Library nem no Google Books "
                       "(livro pouco catalogado ou sem conexão). Informe o título à mão.")
    url = (livro.url if livro else "") or f"https://openlibrary.org/isbn/{codigo}"
    _validar_url(url)
    item = Item(titulo=titulo_final[:500], tipo=tipo or TipoItem.LIVRO, isbn=codigo, url=url,
                ano=livro.ano if livro else None, criado_por=usuario,
                paginas_total=livro.paginas_total if livro else None)
    if livro and livro.editora:
        # Livro sem periódico: a editora é o "onde" (como no Crossref).
        item.onde = catalogo.obter_ou_criar_veiculo(usuario, livro.editora[:300], "editora")
    item.save()
    catalogo.definir_autores(usuario, item, autores or (livro.autores if livro else []))
    return item, True


def responsavel_pelo_item(item: Item):
    """Quem pode editar o item do catálogo (ADR 0086): o dono, se ainda tem o item na lista
    ou se é autor dele (ADR 0090); senão, quem o registrou há mais tempo. Sem ninguém com o
    item, ninguém edita."""
    if item.criado_por_id and (
            item.registros.filter(usuario_id=item.criado_por_id).exists()
            or item.autorias.filter(autor__perfil__usuario_id=item.criado_por_id).exists()):
        return item.criado_por
    mais_antigo = item.registros.order_by("criado_em", "id").select_related("usuario").first()
    return mais_antigo.usuario if mais_antigo else None


def pode_editar_item(usuario, item: Item) -> bool:
    if not getattr(usuario, "is_authenticated", False):
        return False
    if papeis.e_curador(usuario):  # Curadoria do catálogo (ADR 0096)
        return True
    responsavel = responsavel_pelo_item(item)
    return responsavel is not None and responsavel.id == usuario.id


@transaction.atomic
def editar_item(usuario, item_id: int, *, titulo: str, tipo: str,
                autores: list[str] | None = None, ano: int | None = None, url: str = "",
                onde: str = "", onde_categoria: str = "", editora: str = "",
                titulo_obra: str = "", volume: str = "", numero: str = "",
                paginas: str = "", edicao: str = "", isbn: str = "",
                paginas_total: int | None = None, grau: str = "",
                doi: str | None = None) -> Item:
    """Corrige os dados de um item do catálogo. Só quem o cadastrou pode editar,
    porque o item é compartilhado por todos que o registraram.
    `autores=None` mantém os autores; uma lista (mesmo vazia) os substitui.
    `doi=None` mantém o DOI; texto vazio o tira (ADR 0125)."""
    try:
        item = Item.objects.get(id=item_id)
    except Item.DoesNotExist:
        raise NaoEncontrado("item não encontrado") from None
    if not pode_editar_item(usuario, item):
        raise Proibido("só quem cuida deste item pode editá-lo")
    if not titulo.strip():
        raise Invalido("o título não pode ficar vazio")
    if tipo not in TipoItem.values:
        raise Invalido("tipo inválido")
    _validar_url(url.strip())
    item.titulo, item.tipo, item.ano, item.url = titulo.strip(), tipo, ano, url.strip()
    item.onde = catalogo.obter_ou_criar_veiculo(
        usuario, onde, onde_categoria or catalogo.categoria_padrao(tipo))
    item.editora = catalogo.obter_ou_criar_veiculo(usuario, editora, "editora")
    item.titulo_obra, item.volume, item.numero = titulo_obra.strip(), volume.strip(), numero.strip()
    item.paginas, item.edicao = paginas.strip(), edicao.strip()
    item.paginas_total = paginas_total
    item.grau = grau if tipo == TipoItem.TESE and grau in ("mestrado", "doutorado") else ""
    if isbn.strip():
        codigo = isbn_mod.normalizar_isbn(isbn)
        if not codigo:
            raise Invalido("ISBN inválido (confira os dígitos)")
        if Item.objects.filter(isbn=codigo).exclude(id=item.id).exists():
            raise Invalido("já existe outro item com esse ISBN no catálogo")
        item.isbn = codigo
    else:
        item.isbn = None
    meta = None
    if doi is not None:
        if doi.strip():
            codigo_doi = crossref.normalizar_doi(doi)
            if not codigo_doi:
                raise Invalido("DOI inválido: use 10.1234/abcd ou https://doi.org/10.1234/abcd")
            if Item.objects.filter(doi=codigo_doi).exclude(id=item.id).exists():
                raise Invalido("já existe outro item com esse DOI no catálogo")
            # DOI novo, ou ainda sem periódico ou ano (o DOI já salvo sem completar, antes
            # desta busca existir): o Crossref completa o que está vazio.
            # Também quando as referências nunca foram buscadas (ADR 0126).
            if (codigo_doi != item.doi or item.onde is None or item.ano is None
                    or item.referencias_buscadas_em is None):
                meta = crossref.buscar_metadados(codigo_doi)
                item.dados_do_crossref = [] if meta else None
            item.doi = codigo_doi
            if not item.url:  # sem link, o DOI vira o link de "Abrir"
                item.url = f"https://doi.org/{codigo_doi}"
        else:
            item.doi = None
    if meta:
        _completar_pelo_crossref(usuario, item, meta)
    item.save()
    if meta:
        citacoes.guardar_do_crossref(item, meta)
        if meta.referencias:
            item.dados_do_crossref.append(f"{len(meta.referencias)} referências")
    if meta and not autores and meta.autores:
        autores = meta.autores
        item.dados_do_crossref.append("autores")
    if autores is not None:
        catalogo.definir_autores(usuario, item, autores)
    return item


def _completar_pelo_crossref(usuario, item: Item, meta) -> None:
    """Ao ganhar um DOI na edição (ADR 0125), o Crossref preenche só os campos vazios: o que
    a pessoa digitou fica como está. Anota em `item.dados_do_crossref` o que foi preenchido."""
    feitos = item.dados_do_crossref
    if item.ano is None and meta.ano:
        item.ano = meta.ano
        feitos.append("ano")
    if item.onde is None and meta.onde:
        item.onde = catalogo.obter_ou_criar_veiculo(
            usuario, meta.onde, meta.onde_categoria or catalogo.categoria_padrao(item.tipo))
        feitos.append("periódico ou evento")
    if item.editora is None and meta.editora and item.tipo != TipoItem.ARTIGO:
        item.editora = catalogo.obter_ou_criar_veiculo(usuario, meta.editora, "editora")
        feitos.append("editora")
    for campo, nome, limite in (("titulo_obra", "livro ou anais", 500), ("volume", "volume", 30),
                                ("numero", "número", 30), ("paginas", "páginas", 30),
                                ("edicao", "edição", 30)):
        valor = getattr(meta, campo)[:limite]
        if not getattr(item, campo) and valor:
            setattr(item, campo, valor)
            feitos.append(nome)


def item_visivel(leitor, item_id: int) -> Item:
    """O item, se `leitor` pode vê-lo (ADR 0096): alguém o registrou como público, é uma
    publicação, ou o leitor o tem na lista. A curadoria vê o catálogo inteiro. Um item que
    só existe em registros privados de outra pessoa é "não encontrado", como se não existisse.
    Quem cadastrou o item também o vê, mesmo sem tê-lo na lista ("Eu escrevi", ADR 0090),
    e quem o recebeu como indicação de um amigo (ADR 0111)."""
    leitor = leitor if getattr(leitor, "is_authenticated", False) else None
    qs = Item.objects.filter(id=item_id)
    if leitor is not None and (papeis.e_curador(leitor) or qs.filter(criado_por=leitor).exists()
                               or Indicacao.objects.filter(para=leitor, item_id=item_id).exists()):
        item = qs.first()
    else:
        item = catalogo.itens_visiveis(qs, leitor).first()
    if item is None:
        raise NaoEncontrado("item não encontrado")
    return item


@dataclass
class Avaliacoes:
    media: float | None
    total: int


def avaliacoes_publicas(item: Item) -> Avaliacoes:
    """Só avaliações de registros públicos entram na média."""
    r = item.registros.filter(
        visibilidade=Visibilidade.PUBLICO, avaliacao__isnull=False
    ).aggregate(media=Avg("avaliacao"), total=Count("id"))
    return Avaliacoes(round(r["media"], 2) if r["media"] is not None else None, r["total"])


# --- Páginas de autor e de veículo (ADR 0088) -------------------------------

_PUBLICO = Q(registros__visibilidade=Visibilidade.PUBLICO)


@dataclass
class Vitrine:
    """O que as páginas de autor e de veículo mostram."""

    total: int = 0
    primeiro_ano: int | None = None
    ultimo_ano: int | None = None
    meus: list[Registro] = field(default_factory=list)  # do leitor, na ordem da Biblioteca
    outros: list[Item] = field(default_factory=list)  # com pessoas, media e avaliacoes
    coautores: list[Autor] = field(default_factory=list)  # com n (itens em comum)


def vitrine(qs: QuerySet[Item], leitor, autor: Autor | None = None) -> Vitrine:
    """Separa os itens visíveis em "na sua biblioteca" e "no catálogo".

    Pessoas e avaliações contam só registros públicos, como na página do item: um
    registro privado não entra em número nenhum."""
    ids = list(catalogo.itens_visiveis(qs, leitor).values_list("id", flat=True))
    v = Vitrine(total=len(ids))
    if not ids:
        return v
    anos = Item.objects.filter(id__in=ids).aggregate(a=Min("ano"), b=Max("ano"))
    v.primeiro_ano, v.ultimo_ano = anos["a"], anos["b"]
    meus_ids: set[int] = set()
    if leitor is not None:
        v.meus = list(ordem_padrao(
            Registro.objects.filter(usuario=leitor, item_id__in=ids)
            .select_related("item", "item__onde").prefetch_related("item__autorias__autor")
            .annotate(status_ordem=_ORDEM_STATUS)))
        meus_ids = {r.item_id for r in v.meus}
    v.outros = list(
        Item.objects.filter(id__in=set(ids) - meus_ids)
        .annotate(
            pessoas=Count("registros__usuario", filter=_PUBLICO, distinct=True),
            media=Avg("registros__avaliacao", filter=_PUBLICO),
            avaliacoes=Count("registros", distinct=True,
                             filter=_PUBLICO & Q(registros__avaliacao__isnull=False)),
        )
        .select_related("onde").prefetch_related("autorias__autor")
        .order_by(F("ano").desc(nulls_last=True), "titulo"))
    if autor is not None:
        v.coautores = list(
            Autor.objects.filter(autorias__item_id__in=ids).exclude(id=autor.id)
            .annotate(n=Count("autorias__item", distinct=True))
            .order_by("-n", "sobrenome", "nome")[:12])
    return v


# --- Registros --------------------------------------------------------------


def definir_topicos(registro: Registro, nomes: list[str]) -> None:
    limpos = sorted({n.strip().lower() for n in nomes if n.strip()})
    registro.topicos.set([Topico.objects.get_or_create(nome=n)[0] for n in limpos])


def topicos_em_uso(usuario, limite: int = 200) -> list[str]:
    """Tópicos que a pessoa já usa (em itens e cartões), os mais usados primeiro.

    Conta itens e cartões em duas consultas separadas: juntar as duas ligações numa só
    multiplica as linhas e fica lenta com milhares de itens (ADR 0097)."""
    from collections import Counter

    from django.db.models import Count

    from .models import Cartao

    contagem: Counter = Counter()
    for ligacao, dono in ((Registro.topicos.through, "registro__usuario"),
                          (Cartao.topicos.through, "cartao__usuario")):
        for linha in (ligacao.objects.filter(**{dono: usuario})
                      .values("topico__nome").annotate(n=Count("id"))):
            contagem[linha["topico__nome"]] += linha["n"]
    return [n for n, _ in sorted(contagem.items(), key=lambda x: (-x[1], x[0]))[:limite]]


def topicos_do_contexto(usuario, registro_id: int | None) -> list[str]:
    """Os tópicos mais prováveis para um item: os dele, os dos cartões dele e os dos
    itens que estão nas mesmas coleções. Os mais frequentes primeiro."""
    if not registro_id:
        return []
    from collections import Counter

    from .models import Cartao, Entrada

    contagem: Counter = Counter()
    for nome in Topico.objects.filter(registros__id=registro_id,
                                      registros__usuario=usuario).values_list("nome", flat=True):
        contagem[nome] += 3
    for nome in Topico.objects.filter(cartoes__in=Cartao.objects.filter(
            usuario=usuario, registro_id=registro_id)).values_list("nome", flat=True):
        contagem[nome] += 2
    colecoes = Entrada.objects.filter(registro_id=registro_id,
                                      registro__usuario=usuario).values("colecao_id")
    vizinhos = Entrada.objects.filter(colecao_id__in=colecoes).values("registro_id")
    for nome in Topico.objects.filter(registros__id__in=vizinhos,
                                      registros__usuario=usuario).values_list("nome", flat=True):
        contagem[nome] += 1
    return [n for n, _ in sorted(contagem.items(), key=lambda x: (-x[1], x[0]))]


def topicos_sugeridos(usuario, registro_id: int | None = None,
                      em_uso: list[str] | None = None) -> list[str]:
    """Para o campo de tópicos: primeiro os do contexto do item, depois os mais usados.
    em_uso: a lista de topicos_em_uso já calculada, quando a página tem vários campos."""
    ctx = topicos_do_contexto(usuario, registro_id)
    vistos = set(ctx)
    if em_uso is None:
        em_uso = topicos_em_uso(usuario)
    return ctx + [n for n in em_uso if n not in vistos]


def topicos_de_texto(texto: str) -> list[str]:
    return [t for t in texto.split(",") if t.strip()]


def _validar_avaliacao(avaliacao: int | None) -> None:
    if avaliacao is not None and not 0 <= avaliacao <= 5:
        raise Invalido("a avaliação deve estar entre 0 e 5")


@transaction.atomic
def adicionar(
    usuario,
    doi_ou_url: str = "",
    *,
    titulo: str = "",
    tipo: str | None = None,
    status: str = Status.QUERO_ESTUDAR,
    visibilidade: str | None = None,
    topicos: list[str] | None = None,
    autores: list[str] | None = None,
) -> tuple[Registro, bool]:
    """Cadastra (ou reaproveita) o item e cria o registro do usuário.
    Sem visibilidade informada, usa a preferência do usuário (privado, se não definiu).
    Se o usuário já tinha registrado o item, devolve o registro existente."""
    if visibilidade is None:
        visibilidade = perfil_de(usuario).visibilidade_padrao
    item, _ = obter_ou_criar_item(usuario, doi_ou_url, titulo, tipo, autores)
    registro, criado = Registro.objects.get_or_create(
        usuario=usuario,
        item=item,
        defaults={"status": status, "visibilidade": visibilidade, **_datas_iniciais(status),
                  "total": item.paginas_total},
    )
    if criado and topicos:
        definir_topicos(registro, topicos)
    if item.isbn and not item.capa:
        from . import capas

        capas.buscar_capa_oficial(item)  # Open Library; sem capa, fica a gerada
    return registro, criado


def _datas_iniciais(status: str) -> dict:
    hoje = timezone.localdate()
    datas = {}
    if status != Status.QUERO_ESTUDAR:
        datas["iniciado_em"] = hoje
    if status == Status.CONCLUIDO:
        datas["concluido_em"] = hoje
    return datas


def registrar_item(usuario, item_id: int, *, status: str = Status.QUERO_ESTUDAR,
                   visibilidade: str | None = None) -> tuple[Registro, bool]:
    """Põe na lista um item que já está no catálogo (ex.: botão "Quero fazer")."""
    try:
        item = Item.objects.get(id=item_id)
    except Item.DoesNotExist:
        raise NaoEncontrado("item não encontrado") from None
    if visibilidade is None:
        visibilidade = perfil_de(usuario).visibilidade_padrao
    return Registro.objects.get_or_create(
        usuario=usuario, item=item,
        defaults={"status": status, "visibilidade": visibilidade, **_datas_iniciais(status),
                  "total": item.paginas_total},
    )


def meu_registro(usuario, registro_id: int) -> Registro:
    try:
        return Registro.objects.select_related("item").get(id=registro_id, usuario=usuario)
    except Registro.DoesNotExist:
        raise NaoEncontrado("registro não encontrado") from None  # 404, não 403


# Ordenações aceitas na tabela (nome na URL -> expressão). O status segue o fluxo de
# estudo, não a ordem alfabética.
# Ordem da lista de itens (ADR 0087): o que está em andamento primeiro; em espera e
# concluídos por último.
_ORDEM_STATUS = Case(
    *[When(status=v, then=Value(i)) for i, v in enumerate(
        [Status.ESTUDANDO, Status.QUERO_ESTUDAR, Status.PAUSADO, Status.CONCLUIDO])],
    output_field=IntegerField(),
)
ORDENACOES = {
    "titulo": "item__titulo",
    "tipo": "item__tipo",
    "status": "status_ordem",
    "avaliacao": "avaliacao",
    "tempo": "tempo",
    "atualizado": "atualizado_em",
    "adicionado": "criado_em",
}


def ordem_padrao(qs: QuerySet[Registro]) -> QuerySet[Registro]:
    """Por status (em andamento, quero fazer, em espera, concluído) e, em cada grupo, os
    cadastrados mais recentes primeiro (ADR 0087)."""
    return qs.order_by("status_ordem", "-criado_em", "-id")


def ordenar(qs: QuerySet[Registro], ordem: str | None) -> QuerySet[Registro]:
    """Aplica `ordem` ("campo" ou "-campo"); sem ordem válida, fica a ordem padrão."""
    campo = (ordem or "").lstrip("-")
    if campo not in ORDENACOES:
        return ordem_padrao(qs)
    expr = ORDENACOES[campo]
    desc = (ordem or "").startswith("-")
    nulos = {"nulls_last": True}
    chave = F(expr).desc(**nulos) if desc else F(expr).asc(**nulos)
    return qs.order_by(chave, "item__titulo")


SEM_COLECAO = "nenhuma"


def sem_colecao(qs: QuerySet[Registro]) -> QuerySet[Registro]:
    """Itens fora de qualquer coleção (ADR 0085). Práticas não entram: Duolingo e afins
    raramente pertencem a uma coleção, e a prateleira nunca zeraria."""
    return qs.filter(entradas__isnull=True).exclude(item__tipo=TipoItem.PRATICA)


def meus_registros(
    usuario, status: str | list[str] | None = None, topico: str | None = None,
    texto: str | None = None, arquivados: bool = False, tipo: str | list[str] | None = None,
    colecao_id: int | str | None = None, visibilidade: str | list[str] | None = None,
    produzindo: bool | None = None, autoria: list[str] | None = None,
) -> QuerySet[Registro]:
    """A lista do usuário; arquivados ficam de fora, a menos que se peça só eles.
    `produzindo` True deixa só as obras com a marca "Produzindo" (ADR 0114); False deixa tudo
    menos elas (adendo); None não filtra. Status, tipo e visibilidade aceitam um valor ou uma
    lista (ADR 0130); lista vazia não filtra. `autoria` separa as obras de que a pessoa é
    autora ("minhas") das outras ("outras"), adendo à ADR 0130."""
    qs = (Registro.objects.filter(usuario=usuario, arquivado=arquivados)
          .select_related("item", "item__onde")
          .annotate(tempo=Coalesce(Sum("sessoes__minutos"), 0), status_ordem=_ORDEM_STATUS))
    if produzindo is not None:
        qs = qs.filter(producao=produzindo)
    if status:
        qs = qs.filter(status__in=[status] if isinstance(status, str) else status)
    if tipo:
        qs = qs.filter(item__tipo__in=[tipo] if isinstance(tipo, str) else tipo)
    if visibilidade:
        qs = qs.filter(visibilidade__in=[visibilidade] if isinstance(visibilidade, str)
                       else visibilidade)
    qs = filtrar_autoria(qs, usuario, autoria)
    if colecao_id == SEM_COLECAO:
        qs = sem_colecao(qs)
    elif colecao_id:  # só coleções da própria pessoa
        qs = qs.filter(entradas__colecao_id=colecao_id, entradas__colecao__usuario=usuario)
    if topico:
        qs = qs.filter(topicos__nome=topico.strip().lower())
    if texto:
        # Subconsulta: um join com autores aqui multiplicaria a soma de tempo anotada.
        casam = Registro.objects.filter(
            Q(item__titulo__icontains=texto)
            | Q(item__autorias__autor__sobrenome__icontains=texto)
            | Q(item__autorias__autor__nome__icontains=texto)
        ).values("id")
        qs = qs.filter(id__in=casam)
    return qs.prefetch_related("topicos", "item__autorias__autor")


MINHAS_OBRAS, OUTRAS_OBRAS = "minhas", "outras"


def minhas_obras(usuario) -> QuerySet:
    """Ids dos registros da pessoa cujas obras ela escreveu: o autor ligado à conta ("Sou eu",
    ADR 0090) está entre os autores. Subconsulta, para não multiplicar somas anotadas."""
    return Registro.objects.filter(
        usuario=usuario, item__autorias__autor__perfil__usuario=usuario).values("id")


def filtrar_autoria(qs, usuario, autoria: list[str] | None):
    """Grupo Autoria do filtro: lista vazia ou as duas fichas mostram tudo; uma só separa as
    obras da pessoa das outras; nenhuma (ou um valor desconhecido) não mostra nada."""
    marcadas = set(autoria or [])
    if not marcadas or marcadas == {MINHAS_OBRAS, OUTRAS_OBRAS}:
        return qs
    if marcadas == {MINHAS_OBRAS}:
        return qs.filter(id__in=minhas_obras(usuario))
    if marcadas == {OUTRAS_OBRAS}:
        return qs.exclude(id__in=minhas_obras(usuario))
    return qs.none()


def arquivar(usuario, registro_id: int, arquivado: bool = True) -> Registro:
    r = meu_registro(usuario, registro_id)
    r.arquivado = arquivado
    r.save(update_fields=["arquivado", "atualizado_em"])
    return r


def tipos_por_uso(usuario, escolhas=None) -> list[tuple[str, str]]:
    """Os tipos na ordem de uso da pessoa (mais registrados primeiro); empate e tipos
    nunca usados seguem ORDEM_TIPOS."""
    from .models import ORDEM_TIPOS

    escolhas = list(escolhas if escolhas is not None else TipoItem.choices)
    uso = dict(Registro.objects.filter(usuario=usuario).values_list("item__tipo")
               .annotate(n=Count("id"))) if usuario else {}

    def chave(par):
        v = par[0]
        if v == "":
            return (-1, 0, 0)  # "detectar" fica no topo
        return (0, -uso.get(v, 0), ORDEM_TIPOS.index(v) if v in ORDEM_TIPOS else 99)

    return sorted(escolhas, key=chave)


# Rótulos no plural para a faixa de tipos da biblioteca (Itens).
PLURAL_TIPO = {
    "livro": "Livros", "artigo": "Artigos", "curso": "Cursos", "pratica": "Práticas",
    "video": "Vídeos", "documentacao": "Documentação", "podcast": "Podcasts",
    "palestra": "Palestras", "capitulo": "Capítulos", "tese": "Teses",
    "repositorio": "Repositórios", "outro": "Outros",
}


def tipos_na_biblioteca(usuario, arquivados: bool = False) -> list[tuple[str, str, int]]:
    """(tipo, rótulo no plural, quantos) dos tipos que a pessoa tem, do mais usado ao menos."""
    uso = dict(Registro.objects.filter(usuario=usuario, arquivado=arquivados)
               .values_list("item__tipo").annotate(n=Count("id")))
    return [(v, PLURAL_TIPO.get(v, rotulo), uso[v])
            for v, rotulo in tipos_por_uso(usuario) if uso.get(v)]


ATALHOS_NOVO = ["livro", "curso", "pratica", "artigo"]


def atalhos_novo(usuario) -> list[str]:
    """Os atalhos de "+ Novo" (livro, curso, prática, artigo) na ordem de uso da pessoa.
    Curso entrou no lugar de E-book (revisão antes de congelar, 25/12/2026); o e-book virou a
    escolha "Acompanhar em" do atalho Livro, e conta como livro."""
    regs = Registro.objects.filter(usuario=usuario)
    uso = {
        "livro": regs.filter(item__tipo=TipoItem.LIVRO).count(),
        "curso": regs.filter(item__tipo=TipoItem.CURSO).count(),
        "pratica": regs.filter(item__tipo=TipoItem.PRATICA).count(),
        "artigo": regs.filter(item__tipo=TipoItem.ARTIGO).count(),
    }
    return sorted(ATALHOS_NOVO, key=lambda a: (-uso[a], ATALHOS_NOVO.index(a)))


_MANTER = object()  # "não mexer neste campo" (None significa apagar)


def aplicar_datas(r: Registro, status_anterior: str, hoje: date | None = None) -> None:
    """Datas automáticas (ADR 0024): início ao sair de "Quero fazer", conclusão ao
    concluir (e a posição vai ao total); reabrir um concluído apaga a conclusão."""
    hoje = hoje or timezone.localdate()
    if r.status != Status.QUERO_ESTUDAR and r.iniciado_em is None:
        r.iniciado_em = hoje
    if r.status == Status.CONCLUIDO and status_anterior != Status.CONCLUIDO:
        r.concluido_em = r.concluido_em or hoje
        if r.total:
            r.posicao = r.total
    elif r.status != Status.CONCLUIDO:
        r.concluido_em = None


def _validar_progresso(r: Registro) -> None:
    hoje = timezone.localdate()
    if r.total is not None and r.total < 1:
        raise Invalido("o total deve ser pelo menos 1")
    if r.posicao is not None and r.total is not None and r.posicao > r.total:
        raise Invalido(f"onde parei ({r.posicao}) passa do total ({r.total})")
    for campo in ("iniciado_em", "concluido_em"):
        if getattr(r, campo) and getattr(r, campo) > hoje:
            raise Invalido("as datas não podem ser no futuro")
    if r.iniciado_em and r.concluido_em and r.concluido_em < r.iniciado_em:
        raise Invalido("a conclusão não pode ser antes do início")


@transaction.atomic
def atualizar_registro(
    usuario,
    registro_id: int,
    *,
    status: str | None = None,
    avaliacao: int | None = None,
    notas: str | None = None,
    visibilidade: str | None = None,
    topicos: list[str] | None = None,
    limpar_avaliacao: bool = False,
    posicao=_MANTER,
    total=_MANTER,
    medida=_MANTER,
    iniciado_em=_MANTER,
    concluido_em=_MANTER,
    meta_semanal=_MANTER,
    terminar_ate=_MANTER,
    producao: bool | None = None,
) -> Registro:
    r = meu_registro(usuario, registro_id)
    _validar_avaliacao(avaliacao)
    anterior = r.status
    if status == "abandonado":  # estado antigo (ADR 0040): larguei = pausado + arquivado
        status, r.arquivado = Status.PAUSADO, True
    if status is not None:
        r.status = status
    if avaliacao is not None or limpar_avaliacao:
        r.avaliacao = avaliacao
    if notas is not None:
        r.notas = notas
    if visibilidade is not None:
        r.visibilidade = visibilidade
    if producao is not None:  # marca "Produzindo" (ADR 0114)
        r.producao = producao
        if not producao:
            r.etapa_producao = EtapaProducao.INDEFINIDA
    if medida is not _MANTER:
        if medida not in Medida.values:
            raise Invalido("unidade de medida inválida")
        r.medida = medida
    if meta_semanal is not _MANTER and meta_semanal is not None and not 1 <= meta_semanal <= 7:
        raise Invalido("a meta é de 1 a 7 dias por semana")
    # Prazo no passado só é recusado quando muda: o que já passou segue salvo junto do resto.
    if (terminar_ate not in (_MANTER, None) and terminar_ate != r.terminar_ate
            and terminar_ate < timezone.localdate()):
        raise Invalido("o prazo não pode ser no passado")
    for campo, valor in (("posicao", posicao), ("total", total),
                         ("iniciado_em", iniciado_em), ("concluido_em", concluido_em),
                         ("meta_semanal", meta_semanal), ("terminar_ate", terminar_ate)):
        if valor is not _MANTER:
            setattr(r, campo, valor)
    if r.medida == Medida.PERCENTUAL:
        r.total = 100  # e-book: o total é sempre 100%
    aplicar_datas(r, anterior)
    _validar_progresso(r)
    r.save()
    if topicos is not None:
        definir_topicos(r, topicos)
    return r


def definir_etapa_producao(usuario, registro_id: int, etapa: str) -> None:
    """Etapa pessoal; não altera estado de estudo, datas ou publicação."""
    r = meu_registro(usuario, registro_id)
    if not r.producao or etapa not in EtapaProducao.values:
        raise Invalido("etapa de produção inválida")
    Registro.objects.filter(pk=r.pk, usuario=usuario, producao=True).update(
        etapa_producao=etapa, atualizado_em=timezone.now())


@transaction.atomic
def remover_registro(usuario, registro_id: int) -> None:
    """Apaga só o registro da pessoa; o item fica no catálogo para quem mais o tem. Se ela era
    a dona do item, a posse passa para quem o registrou há mais tempo (ADR 0086)."""
    registro = meu_registro(usuario, registro_id)
    item = registro.item
    registro.delete()
    if item.criado_por_id == usuario.id:
        proximo = item.registros.order_by("criado_em", "id").first()
        if proximo:
            item.criado_por_id = proximo.usuario_id
            item.save(update_fields=["criado_por"])


# --- Social -----------------------------------------------------------------


def perfil_de(usuario) -> Perfil:
    return Perfil.objects.get_or_create(usuario=usuario)[0]


VISOES = ("cards", "tabela", "kanban", "estante")


def visao(usuario, pagina: str, pedida: str | None) -> str:
    """Visão da página: a pedida na URL (e passa a ser lembrada) ou a última usada."""
    p = perfil_de(usuario)
    if pedida in VISOES:
        if p.visoes.get(pagina) != pedida:
            p.visoes[pagina] = pedida
            p.save(update_fields=["visoes"])
        return pedida
    return p.visoes.get(pagina, "cards")


def atualizar_conta(usuario, *, nome: str, bio: str, visibilidade_padrao: str,
                    interesses: str | None = None, avatar: str | None = None,
                    cor_avatar: str | None = None, constancia_para: str | None = None,
                    compartilhar_minutos: bool | None = None) -> None:
    from . import avatares

    if visibilidade_padrao not in Visibilidade.values:
        raise Invalido("visibilidade inválida")
    if avatar and avatar not in avatares.BICHOS or cor_avatar and cor_avatar not in avatares.CORES:
        raise Invalido("avatar inválido")
    partes = nome.strip().split(" ", 1)
    usuario.first_name = partes[0][:150]
    usuario.last_name = partes[1][:150] if len(partes) > 1 else ""
    usuario.save(update_fields=["first_name", "last_name"])
    p = perfil_de(usuario)
    p.bio, p.visibilidade_padrao = bio.strip()[:300], visibilidade_padrao
    if avatar is not None:
        p.avatar = avatar
    if cor_avatar is not None:
        p.cor_avatar = cor_avatar
    if constancia_para:
        if constancia_para not in Perfil.ConstanciaPara.values:
            raise Invalido("opção de constância inválida")
        p.constancia_para = constancia_para
    if compartilhar_minutos is not None:
        p.compartilhar_minutos = compartilhar_minutos
    if interesses is not None:
        p.interesses = ", ".join(
            dict.fromkeys(i.strip().lower() for i in interesses.split(",") if i.strip())
        )[:300]
    p.save()


@transaction.atomic
def concluir_boas_vindas(usuario, *, doi_ou_url: str = "", titulo: str = "",
                         interesses: list[str], dias_por_semana: int, publico: bool,
                         pratica: bool = False) -> Registro | None:
    """Aplica as respostas da tela de boas-vindas. Devolve o primeiro registro, se houver."""
    from .estudo import definir_meta  # import tardio: estudo importa este módulo

    p = perfil_de(usuario)
    p.visibilidade_padrao = Visibilidade.PUBLICO if publico else Visibilidade.PRIVADO
    p.interesses = ", ".join(sorted({i.strip().lower() for i in interesses if i.strip()}))
    p.save()
    definir_meta(usuario, TipoMeta.DIAS, dias_por_semana)
    if not (doi_ou_url.strip() or titulo.strip()):
        return None
    registro, _ = adicionar(usuario, doi_ou_url, titulo=titulo, status=Status.ESTUDANDO,
                            tipo=TipoItem.PRATICA if pratica else None, topicos=interesses)
    return registro


@dataclass
class Passo:
    chave: str
    texto: str
    feito: bool


def proximos_passos(usuario) -> list[Passo] | None:
    """Os primeiros passos e se já foram feitos; None se a pessoa ocultou o cartão
    ou se já fez tudo."""
    p = perfil_de(usuario)
    if p.ocultar_proximos_passos:
        return None
    passos = [
        Passo("item", "Adicionar o primeiro item", usuario.registros.exists()),
        Passo("tempo", "Registrar um tempo de estudo", usuario.sessoes.exists()),
        Passo("colecao", "Criar uma coleção: uma trilha, um projeto ou uma obra",
              usuario.colecoes.exists()),
        *([Passo("seguir", "Seguir alguém", usuario.seguindo.exists())]
          if recursos.ligado("social") else []),
    ]
    return None if all(x.feito for x in passos) else passos


def cartao_de_passos(usuario) -> dict | None:
    """Resumo para o cartão: quantos feitos e qual o próximo (o primeiro pendente)."""
    passos = proximos_passos(usuario)
    if not passos:
        return None
    return {"total": len(passos), "feitos": sum(p.feito for p in passos),
            "proximo": next(p for p in passos if not p.feito)}


def ocultar_proximos_passos(usuario) -> None:
    p = perfil_de(usuario)
    p.ocultar_proximos_passos = True
    p.save(update_fields=["ocultar_proximos_passos"])


@dataclass
class Pessoa:
    usuario: object
    publicos: int
    seguidores: int
    sigo: bool


def buscar_pessoas(leitor, texto: str = "", limite: int = 30) -> list[Pessoa]:
    """Pessoas para seguir. Quem está logado vê todo mundo do servidor: o social é para
    acompanhar a constância de amigos, que podem não ter nada público (revisão de 06/12).
    Sem login, só aparece quem tem algo público, ou quem é buscado pelo username exato."""
    t = texto.strip().lstrip("@")
    qs = User.objects.filter(is_active=True).annotate(
        publicos=Count("registros", filter=Q(registros__visibilidade=Visibilidade.PUBLICO),
                       distinct=True),
        n_seguidores=Count("seguidores", distinct=True),
    ).select_related("perfil")
    if t:
        qs = qs.filter(
            Q(username__icontains=t) | Q(first_name__icontains=t) | Q(last_name__icontains=t))
    if leitor is None:
        qs = qs.filter(Q(publicos__gt=0) | Q(username__iexact=t) if t else Q(publicos__gt=0))
    if leitor is not None:
        qs = qs.exclude(id=leitor.id)
    qs = qs.order_by("-n_seguidores", "-publicos", "username")[:limite]
    sigo = (
        set(Seguir.objects.filter(seguidor=leitor).values_list("seguido_id", flat=True))
        if leitor is not None else set()
    )
    return [Pessoa(u, u.publicos, u.n_seguidores, u.id in sigo) for u in qs]


def _publicos(qs: QuerySet[Registro]) -> QuerySet[Registro]:
    return qs.filter(visibilidade=Visibilidade.PUBLICO)


@dataclass
class PerfilPublico:
    usuario: object
    registros: QuerySet[Registro]
    seguidores: int
    seguindo: int


def perfil_publico(username: str) -> PerfilPublico:
    try:
        u = User.objects.get(username=username)
    except User.DoesNotExist:
        raise NaoEncontrado("usuário não encontrado") from None
    regs = _publicos(Registro.objects.filter(usuario=u)).select_related("item", "item__onde")
    return PerfilPublico(
        u,
        regs.prefetch_related("topicos", "item__autorias__autor"),
        Seguir.objects.filter(seguido=u).count(),
        Seguir.objects.filter(seguidor=u).count(),
    )


def segue(usuario, alvo) -> bool:
    return Seguir.objects.filter(seguidor=usuario, seguido=alvo).exists()


def sao_amigos(a, b) -> bool:
    """Um segue o outro nos dois sentidos (ADR 0077). Seguir de volta vale como aceitar."""
    return (Seguir.objects.filter(seguidor=a, seguido=b).exists()
            and Seguir.objects.filter(seguidor=b, seguido=a).exists())


def ve_constancia(visitante, dono) -> bool:
    """Se `visitante` pode ver a constância de `dono` (ADR 0117)."""
    if visitante == dono:
        return True
    if not getattr(visitante, "is_authenticated", False):
        return False
    para = perfil_de(dono).constancia_para
    if para == Perfil.ConstanciaPara.TODOS:
        return True
    return para == Perfil.ConstanciaPara.AMIGOS and sao_amigos(visitante, dono)


def seguir(usuario, username: str) -> None:
    alvo = perfil_publico(username).usuario
    if alvo == usuario:
        raise Invalido("você não pode seguir a si mesmo")
    Seguir.objects.get_or_create(seguidor=usuario, seguido=alvo)


def deixar_de_seguir(usuario, username: str) -> None:
    Seguir.objects.filter(seguidor=usuario, seguido__username=username).delete()


def seguidores_de(username: str) -> list:
    """Quem segue `username`, do mais recente para o mais antigo (ADR 0070)."""
    alvo = perfil_publico(username).usuario
    return [s.seguidor for s in Seguir.objects.filter(seguido=alvo)
            .select_related("seguidor__perfil").order_by("-criado_em")]


def seguidos_por(username: str) -> list:
    """Quem `username` segue (ADR 0070)."""
    alvo = perfil_publico(username).usuario
    return [s.seguido for s in Seguir.objects.filter(seguidor=alvo)
            .select_related("seguido__perfil").order_by("-criado_em")]


def feed(usuario, limite: int = 50) -> QuerySet[Registro]:
    seguidos = Seguir.objects.filter(seguidor=usuario).values("seguido")
    qs = _publicos(Registro.objects.filter(usuario__in=seguidos))
    qs = qs.select_related("item", "item__onde", "usuario")
    return qs.prefetch_related("topicos", "item__autorias__autor")[:limite]
