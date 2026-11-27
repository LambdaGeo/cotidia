"""Regras de negócio e autorização.

Toda interface (API, MCP, páginas web) passa por aqui. A autorização mora nesta
camada, e não nas rotas, para que nenhuma interface consiga contorná-la.

Regra principal: um registro privado nunca aparece para outra pessoa. Quando
alguém pede um registro que não é seu, respondemos "não encontrado", para não
revelar que ele existe.
"""

import re
from dataclasses import dataclass, field

from sqlalchemy import func
from sqlmodel import Session, col, select

from . import seguranca
from .crossref import BuscaMetadados, normalizar_doi
from .models import (
    Item,
    Registro,
    RegistroTopico,
    Seguir,
    Status,
    TipoItem,
    TokenPessoal,
    Topico,
    Usuario,
    Visibilidade,
    agora,
)

# --- Erros de domínio (cada interface traduz para o seu formato) -----------


class ErroDominio(Exception):
    pass


class NaoEncontrado(ErroDominio):
    pass


class Conflito(ErroDominio):
    pass


class Invalido(ErroDominio):
    pass


class Proibido(ErroDominio):
    pass


class CredenciaisInvalidas(ErroDominio):
    pass


# --- Usuários e autenticação ------------------------------------------------

_USERNAME = re.compile(r"^[a-z0-9_]{3,30}$")


def cadastrar_usuario(s: Session, username: str, nome: str, senha: str) -> Usuario:
    username = username.strip().lower()
    if not _USERNAME.match(username):
        raise Invalido("username deve ter 3 a 30 caracteres: letras minúsculas, números ou _")
    if len(senha) < 8:
        raise Invalido("a senha deve ter pelo menos 8 caracteres")
    if s.exec(select(Usuario).where(Usuario.username == username)).first():
        raise Conflito("username já está em uso")
    u = Usuario(username=username, nome=nome.strip(), senha_hash=seguranca.hash_senha(senha))
    s.add(u)
    s.commit()
    s.refresh(u)
    return u


def autenticar(s: Session, username: str, senha: str) -> Usuario:
    u = s.exec(select(Usuario).where(Usuario.username == username.strip().lower())).first()
    if not u or not seguranca.senha_confere(senha, u.senha_hash):
        raise CredenciaisInvalidas("usuário ou senha incorretos")
    return u


def usuario_por_id(s: Session, usuario_id: int) -> Usuario | None:
    return s.get(Usuario, usuario_id)


def _usuario_por_username(s: Session, username: str) -> Usuario:
    u = s.exec(select(Usuario).where(Usuario.username == username.lower())).first()
    if not u:
        raise NaoEncontrado("usuário não encontrado")
    return u


def criar_token_pessoal(s: Session, usuario: Usuario, nome: str) -> tuple[TokenPessoal, str]:
    """Devolve o registro do token e o valor em claro, que só é mostrado agora."""
    valor = seguranca.novo_token_pessoal()
    t = TokenPessoal(usuario_id=usuario.id, nome=nome, token_hash=seguranca.hash_token(valor))
    s.add(t)
    s.commit()
    s.refresh(t)
    return t, valor


def revogar_token_pessoal(s: Session, usuario: Usuario, token_id: int) -> None:
    t = s.get(TokenPessoal, token_id)
    if not t or t.usuario_id != usuario.id:
        raise NaoEncontrado("token não encontrado")
    t.revogado = True
    s.add(t)
    s.commit()


def usuario_por_token_pessoal(s: Session, valor: str) -> Usuario | None:
    t = s.exec(
        select(TokenPessoal).where(TokenPessoal.token_hash == seguranca.hash_token(valor))
    ).first()
    if not t or t.revogado:
        return None
    return s.get(Usuario, t.usuario_id)


# --- Catálogo de itens -----------------------------------------------------


def _validar_url(url: str | None) -> None:
    # Só http(s): uma URL "javascript:..." viraria XSS no link da página pública.
    if url is not None and not url.lower().startswith(("http://", "https://")):
        raise Invalido("informe um DOI ou uma URL http(s)")


def criar_item(
    s: Session,
    usuario: Usuario,
    buscar: BuscaMetadados,
    *,
    doi_ou_url: str | None = None,
    titulo: str | None = None,
    tipo: TipoItem | None = None,
    autores: str | None = None,
    ano: int | None = None,
) -> tuple[Item, bool]:
    """Cria um item ou reaproveita o existente com o mesmo DOI. Devolve (item, criado)."""
    doi = normalizar_doi(doi_ou_url) if doi_ou_url else None
    if doi:
        existente = s.exec(select(Item).where(Item.doi == doi)).first()
        if existente:
            return existente, False
    meta = buscar(doi) if doi else None
    url = doi_ou_url.strip() if doi_ou_url and not doi else (meta.url if meta else None)
    _validar_url(url)
    titulo_final = titulo or (meta.titulo if meta else None)
    if not titulo_final:
        raise Invalido("informe o título (não foi possível obtê-lo pelo DOI)")
    item = Item(
        titulo=titulo_final,
        tipo=tipo or (meta.tipo if meta else TipoItem.OUTRO),
        autores=autores if autores is not None else (meta.autores if meta else ""),
        ano=ano if ano is not None else (meta.ano if meta else None),
        doi=doi,
        url=url,
        criado_por=usuario.id,
    )
    s.add(item)
    s.commit()
    s.refresh(item)
    return item, True


def buscar_itens(s: Session, texto: str, limite: int = 20) -> list[Item]:
    padrao = f"%{texto.strip().lower()}%"
    consulta = (
        select(Item)
        .where(
            func.lower(Item.titulo).like(padrao)
            | func.lower(Item.autores).like(padrao)
            | func.lower(func.coalesce(Item.doi, "")).like(padrao)
        )
        .order_by(Item.titulo)
        .limit(limite)
    )
    return list(s.exec(consulta))


@dataclass
class DetalheItem:
    item: Item
    media_avaliacao: float | None
    num_avaliacoes: int


def detalhe_item(s: Session, item_id: int) -> DetalheItem:
    item = s.get(Item, item_id)
    if not item:
        raise NaoEncontrado("item não encontrado")
    # Só avaliações públicas entram na média.
    media, n = s.exec(
        select(func.avg(Registro.avaliacao), func.count(Registro.avaliacao)).where(
            Registro.item_id == item_id,
            Registro.visibilidade == Visibilidade.PUBLICO,
            col(Registro.avaliacao).is_not(None),
        )
    ).one()
    return DetalheItem(item, round(media, 2) if media is not None else None, n)


def editar_item(s: Session, usuario: Usuario, item_id: int, **campos) -> Item:
    item = s.get(Item, item_id)
    if not item:
        raise NaoEncontrado("item não encontrado")
    if item.criado_por != usuario.id:
        raise Proibido("só quem cadastrou o item pode editá-lo")
    _validar_url(campos.get("url"))
    for nome, valor in campos.items():
        if valor is not None:
            setattr(item, nome, valor)
    s.add(item)
    s.commit()
    s.refresh(item)
    return item


# --- Registros (a relação pessoal com um item) -----------------------------


@dataclass
class RegistroDetalhado:
    registro: Registro
    item: Item
    username: str
    topicos: list[str] = field(default_factory=list)


def _definir_topicos(s: Session, registro: Registro, nomes: list[str]) -> None:
    for rt in s.exec(select(RegistroTopico).where(RegistroTopico.registro_id == registro.id)):
        s.delete(rt)
    for nome in sorted({n.strip().lower() for n in nomes if n.strip()}):
        t = s.exec(select(Topico).where(Topico.nome == nome)).first()
        if not t:
            t = Topico(nome=nome)
            s.add(t)
            s.flush()
        s.add(RegistroTopico(registro_id=registro.id, topico_id=t.id))


def _detalhar(s: Session, r: Registro) -> RegistroDetalhado:
    topicos = s.exec(
        select(Topico.nome)
        .join(RegistroTopico, RegistroTopico.topico_id == Topico.id)
        .where(RegistroTopico.registro_id == r.id)
        .order_by(Topico.nome)
    ).all()
    dono = s.get(Usuario, r.usuario_id)
    return RegistroDetalhado(r, s.get(Item, r.item_id), dono.username, list(topicos))


def _validar_avaliacao(avaliacao: int | None) -> None:
    if avaliacao is not None and not 0 <= avaliacao <= 5:
        raise Invalido("a avaliação deve estar entre 0 e 5")


def registrar(
    s: Session,
    usuario: Usuario,
    item_id: int,
    *,
    status: Status = Status.QUERO_ESTUDAR,
    avaliacao: int | None = None,
    notas: str = "",
    visibilidade: Visibilidade = Visibilidade.PRIVADO,
    topicos: list[str] | None = None,
) -> RegistroDetalhado:
    if not s.get(Item, item_id):
        raise NaoEncontrado("item não encontrado")
    _validar_avaliacao(avaliacao)
    existente = s.exec(
        select(Registro).where(Registro.usuario_id == usuario.id, Registro.item_id == item_id)
    ).first()
    if existente:
        raise Conflito("você já registrou este item; atualize o registro existente")
    r = Registro(
        usuario_id=usuario.id,
        item_id=item_id,
        status=status,
        avaliacao=avaliacao,
        notas=notas,
        visibilidade=visibilidade,
    )
    s.add(r)
    s.flush()
    _definir_topicos(s, r, topicos or [])
    s.commit()
    s.refresh(r)
    return _detalhar(s, r)


def _meu_registro(s: Session, usuario: Usuario, registro_id: int) -> Registro:
    r = s.get(Registro, registro_id)
    if not r or r.usuario_id != usuario.id:
        raise NaoEncontrado("registro não encontrado")  # 404, não 403: não revela que existe
    return r


def obter_meu_registro(s: Session, usuario: Usuario, registro_id: int) -> RegistroDetalhado:
    return _detalhar(s, _meu_registro(s, usuario, registro_id))


def meu_registro_do_item(s: Session, usuario: Usuario, item_id: int) -> Registro | None:
    return s.exec(
        select(Registro).where(Registro.usuario_id == usuario.id, Registro.item_id == item_id)
    ).first()


def listar_meus_registros(
    s: Session, usuario: Usuario, status: Status | None = None, topico: str | None = None
) -> list[RegistroDetalhado]:
    consulta = select(Registro).where(Registro.usuario_id == usuario.id)
    if status:
        consulta = consulta.where(Registro.status == status)
    if topico:
        consulta = (
            consulta.join(RegistroTopico, RegistroTopico.registro_id == Registro.id)
            .join(Topico, Topico.id == RegistroTopico.topico_id)
            .where(Topico.nome == topico.strip().lower())
        )
    consulta = consulta.order_by(col(Registro.atualizado_em).desc())
    return [_detalhar(s, r) for r in s.exec(consulta)]


def atualizar_registro(
    s: Session,
    usuario: Usuario,
    registro_id: int,
    *,
    status: Status | None = None,
    avaliacao: int | None = None,
    notas: str | None = None,
    visibilidade: Visibilidade | None = None,
    topicos: list[str] | None = None,
) -> RegistroDetalhado:
    r = _meu_registro(s, usuario, registro_id)
    _validar_avaliacao(avaliacao)
    if status is not None:
        r.status = status
    if avaliacao is not None:
        r.avaliacao = avaliacao
    if notas is not None:
        r.notas = notas
    if visibilidade is not None:
        r.visibilidade = visibilidade
    if topicos is not None:
        _definir_topicos(s, r, topicos)
    r.atualizado_em = agora()
    s.add(r)
    s.commit()
    s.refresh(r)
    return _detalhar(s, r)


def remover_registro(s: Session, usuario: Usuario, registro_id: int) -> None:
    r = _meu_registro(s, usuario, registro_id)
    _definir_topicos(s, r, [])
    s.delete(r)
    s.commit()


# --- Social: perfil, seguir, feed ------------------------------------------


def _publicos(consulta):
    return consulta.where(Registro.visibilidade == Visibilidade.PUBLICO)


@dataclass
class Perfil:
    usuario: Usuario
    registros: list[RegistroDetalhado]
    seguidores: int
    seguindo: int


def perfil_publico(s: Session, username: str) -> Perfil:
    u = _usuario_por_username(s, username)
    regs = s.exec(
        _publicos(select(Registro).where(Registro.usuario_id == u.id)).order_by(
            col(Registro.atualizado_em).desc()
        )
    )
    seguidores = s.exec(select(func.count()).where(Seguir.seguido_id == u.id)).one()
    seguindo = s.exec(select(func.count()).where(Seguir.seguidor_id == u.id)).one()
    return Perfil(u, [_detalhar(s, r) for r in regs], seguidores, seguindo)


def seguir(s: Session, usuario: Usuario, username: str) -> None:
    alvo = _usuario_por_username(s, username)
    if alvo.id == usuario.id:
        raise Invalido("você não pode seguir a si mesmo")
    if not s.get(Seguir, (usuario.id, alvo.id)):
        s.add(Seguir(seguidor_id=usuario.id, seguido_id=alvo.id))
        s.commit()


def deixar_de_seguir(s: Session, usuario: Usuario, username: str) -> None:
    alvo = _usuario_por_username(s, username)
    rel = s.get(Seguir, (usuario.id, alvo.id))
    if rel:
        s.delete(rel)
        s.commit()


def feed(s: Session, usuario: Usuario, limite: int = 50) -> list[RegistroDetalhado]:
    seguidos = select(Seguir.seguido_id).where(Seguir.seguidor_id == usuario.id)
    consulta = (
        _publicos(select(Registro).where(col(Registro.usuario_id).in_(seguidos)))
        .order_by(col(Registro.atualizado_em).desc())
        .limit(limite)
    )
    return [_detalhar(s, r) for r in s.exec(consulta)]
