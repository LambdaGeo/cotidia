"""Regras de negócio e autorização.

As páginas web e o servidor MCP passam por aqui. A autorização mora nesta camada,
e não nas views, para que nenhuma interface consiga contorná-la.

Regra principal: um registro privado nunca aparece para outra pessoa. Quando alguém
pede um registro que não é seu, respondemos "não encontrado", para não revelar
que ele existe.
"""

import hashlib
import secrets
from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Avg, Count, Q, QuerySet
from django.utils import timezone

from . import crossref
from .models import Item, Registro, Seguir, Status, TipoItem, TokenPessoal, Topico, Visibilidade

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
    usuario, doi_ou_url: str, titulo: str = "", tipo: str | None = None
) -> tuple[Item, bool]:
    """Reaproveita o item com o mesmo DOI (ou URL); senão cria, com metadados do Crossref."""
    if not doi_ou_url or not doi_ou_url.strip():
        raise Invalido("informe um DOI ou uma URL")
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
    titulo_final = titulo.strip() or (meta.titulo if meta else "")
    if not titulo_final:
        raise Invalido("informe o título (não foi possível obtê-lo pelo DOI)")
    item = Item.objects.create(
        titulo=titulo_final,
        tipo=tipo or (meta.tipo if meta else TipoItem.OUTRO),
        autores=meta.autores if meta else "",
        ano=meta.ano if meta else None,
        doi=doi,
        url=url,
        criado_por=usuario,
    )
    return item, True


def pode_editar_item(usuario, item: Item) -> bool:
    return item.criado_por_id == usuario.id


def editar_item(usuario, item_id: int, *, titulo: str, tipo: str, autores: str = "",
                ano: int | None = None, url: str = "") -> Item:
    """Corrige os dados de um item do catálogo. Só quem o cadastrou pode editar,
    porque o item é compartilhado por todos que o registraram."""
    try:
        item = Item.objects.get(id=item_id)
    except Item.DoesNotExist:
        raise NaoEncontrado("item não encontrado") from None
    if not pode_editar_item(usuario, item):
        raise Proibido("só quem cadastrou o item pode editá-lo")
    if not titulo.strip():
        raise Invalido("o título não pode ficar vazio")
    if tipo not in TipoItem.values:
        raise Invalido("tipo inválido")
    _validar_url(url.strip())
    item.titulo, item.tipo, item.autores = titulo.strip(), tipo, autores.strip()
    item.ano, item.url = ano, url.strip()
    item.save()
    return item


def buscar_itens(texto: str, limite: int = 20) -> QuerySet[Item]:
    t = texto.strip()
    return Item.objects.filter(
        Q(titulo__icontains=t) | Q(autores__icontains=t) | Q(doi__icontains=t)
    )[:limite]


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


# --- Registros --------------------------------------------------------------


def definir_topicos(registro: Registro, nomes: list[str]) -> None:
    limpos = sorted({n.strip().lower() for n in nomes if n.strip()})
    registro.topicos.set([Topico.objects.get_or_create(nome=n)[0] for n in limpos])


def topicos_de_texto(texto: str) -> list[str]:
    return [t for t in texto.split(",") if t.strip()]


def _validar_avaliacao(avaliacao: int | None) -> None:
    if avaliacao is not None and not 0 <= avaliacao <= 5:
        raise Invalido("a avaliação deve estar entre 0 e 5")


@transaction.atomic
def adicionar(
    usuario,
    doi_ou_url: str,
    *,
    titulo: str = "",
    tipo: str | None = None,
    status: str = Status.QUERO_ESTUDAR,
    visibilidade: str = Visibilidade.PRIVADO,
    topicos: list[str] | None = None,
) -> tuple[Registro, bool]:
    """Cadastra (ou reaproveita) o item e cria o registro do usuário.
    Se o usuário já tinha registrado o item, devolve o registro existente."""
    item, _ = obter_ou_criar_item(usuario, doi_ou_url, titulo, tipo)
    registro, criado = Registro.objects.get_or_create(
        usuario=usuario,
        item=item,
        defaults={"status": status, "visibilidade": visibilidade},
    )
    if criado and topicos:
        definir_topicos(registro, topicos)
    return registro, criado


def meu_registro(usuario, registro_id: int) -> Registro:
    try:
        return Registro.objects.select_related("item").get(id=registro_id, usuario=usuario)
    except Registro.DoesNotExist:
        raise NaoEncontrado("registro não encontrado") from None  # 404, não 403


def meus_registros(
    usuario, status: str | None = None, topico: str | None = None, texto: str | None = None
) -> QuerySet[Registro]:
    qs = Registro.objects.filter(usuario=usuario).select_related("item")
    if status:
        qs = qs.filter(status=status)
    if topico:
        qs = qs.filter(topicos__nome=topico.strip().lower())
    if texto:
        qs = qs.filter(Q(item__titulo__icontains=texto) | Q(item__autores__icontains=texto))
    return qs.prefetch_related("topicos")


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
) -> Registro:
    r = meu_registro(usuario, registro_id)
    _validar_avaliacao(avaliacao)
    if status is not None:
        r.status = status
    if avaliacao is not None or limpar_avaliacao:
        r.avaliacao = avaliacao
    if notas is not None:
        r.notas = notas
    if visibilidade is not None:
        r.visibilidade = visibilidade
    r.save()
    if topicos is not None:
        definir_topicos(r, topicos)
    return r


def remover_registro(usuario, registro_id: int) -> None:
    meu_registro(usuario, registro_id).delete()


# --- Social -----------------------------------------------------------------


def _publicos(qs: QuerySet[Registro]) -> QuerySet[Registro]:
    return qs.filter(visibilidade=Visibilidade.PUBLICO)


@dataclass
class Perfil:
    usuario: object
    registros: QuerySet[Registro]
    seguidores: int
    seguindo: int


def perfil_publico(username: str) -> Perfil:
    try:
        u = User.objects.get(username=username)
    except User.DoesNotExist:
        raise NaoEncontrado("usuário não encontrado") from None
    regs = _publicos(Registro.objects.filter(usuario=u)).select_related("item")
    return Perfil(
        u,
        regs.prefetch_related("topicos"),
        Seguir.objects.filter(seguido=u).count(),
        Seguir.objects.filter(seguidor=u).count(),
    )


def segue(usuario, alvo) -> bool:
    return Seguir.objects.filter(seguidor=usuario, seguido=alvo).exists()


def seguir(usuario, username: str) -> None:
    alvo = perfil_publico(username).usuario
    if alvo == usuario:
        raise Invalido("você não pode seguir a si mesmo")
    Seguir.objects.get_or_create(seguidor=usuario, seguido=alvo)


def deixar_de_seguir(usuario, username: str) -> None:
    Seguir.objects.filter(seguidor=usuario, seguido__username=username).delete()


def feed(usuario, limite: int = 50) -> QuerySet[Registro]:
    seguidos = Seguir.objects.filter(seguidor=usuario).values("seguido")
    qs = _publicos(Registro.objects.filter(usuario__in=seguidos))
    return qs.select_related("item", "usuario").prefetch_related("topicos")[:limite]


# --- Tokens pessoais (MCP) --------------------------------------------------

# Prefixo público, não é segredo: ajuda a reconhecer tokens vazados em logs.
PREFIXO_TOKEN = "at_"  # noqa: S105 # nosec B105


def _hash(valor: str) -> str:
    return hashlib.sha256(valor.encode()).hexdigest()


def criar_token(usuario, nome: str) -> tuple[TokenPessoal, str]:
    """Devolve o token e o valor em claro, que só é mostrado agora."""
    valor = PREFIXO_TOKEN + secrets.token_urlsafe(32)
    t = TokenPessoal.objects.create(usuario=usuario, nome=nome or "mcp", token_hash=_hash(valor))
    return t, valor


def revogar_token(usuario, token_id: int) -> None:
    if not TokenPessoal.objects.filter(id=token_id, usuario=usuario).update(revogado=True):
        raise NaoEncontrado("token não encontrado")


def usuario_por_token(valor: str):
    t = (
        TokenPessoal.objects.filter(token_hash=_hash(valor), revogado=False)
        .select_related("usuario")
        .first()
    )
    if not t or not t.usuario.is_active:
        return None
    TokenPessoal.objects.filter(id=t.id).update(usado_em=timezone.now())
    return t.usuario
