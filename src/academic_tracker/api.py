"""Rotas da API REST (prefixo /api). As rotas só traduzem HTTP <-> serviços."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from . import seguranca, servicos
from .esquemas import (
    CadastroIn,
    ItemDetalheOut,
    ItemEdicaoIn,
    ItemIn,
    ItemOut,
    LoginIn,
    PerfilOut,
    RegistroEdicaoIn,
    RegistroIn,
    RegistroOut,
    TokenOut,
    TokenPessoalIn,
    TokenPessoalOut,
    UsuarioOut,
)
from .models import Status, Usuario

router = APIRouter(prefix="/api")
_bearer = HTTPBearer(auto_error=False)


def sessao(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as s:
        yield s


SessaoDep = Annotated[Session, Depends(sessao)]


def usuario_logado(
    request: Request,
    s: SessaoDep,
    cred: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Usuario:
    erro = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "não autenticado", {"WWW-Authenticate": "Bearer"}
    )
    if not cred:
        raise erro
    uid = seguranca.usuario_id_do_jwt(cred.credentials, request.app.state.config.chave_secreta)
    u = servicos.usuario_por_id(s, uid) if uid else None
    if not u:
        raise erro
    return u


LogadoDep = Annotated[Usuario, Depends(usuario_logado)]


# --- Autenticação -----------------------------------------------------------


@router.post("/auth/cadastro", response_model=UsuarioOut, status_code=201, tags=["auth"])
def cadastro(dados: CadastroIn, s: SessaoDep):
    return servicos.cadastrar_usuario(s, dados.username, dados.nome, dados.senha)


@router.post("/auth/login", response_model=TokenOut, tags=["auth"])
def login(dados: LoginIn, request: Request, s: SessaoDep):
    u = servicos.autenticar(s, dados.username, dados.senha)
    cfg = request.app.state.config
    return TokenOut(access_token=seguranca.criar_jwt(u.id, cfg.chave_secreta, cfg.minutos_token))


@router.get("/me", response_model=UsuarioOut, tags=["auth"])
def eu(u: LogadoDep):
    return u


@router.post("/me/tokens", response_model=TokenPessoalOut, status_code=201, tags=["auth"])
def novo_token(dados: TokenPessoalIn, u: LogadoDep, s: SessaoDep):
    t, valor = servicos.criar_token_pessoal(s, u, dados.nome)
    return TokenPessoalOut(id=t.id, nome=t.nome, token=valor)


@router.delete("/me/tokens/{token_id}", status_code=204, tags=["auth"])
def revogar_token(token_id: int, u: LogadoDep, s: SessaoDep):
    servicos.revogar_token_pessoal(s, u, token_id)


# --- Itens ------------------------------------------------------------------


@router.post("/itens", response_model=ItemOut, tags=["itens"])
def criar_item(dados: ItemIn, request: Request, u: LogadoDep, s: SessaoDep):
    item, _ = servicos.criar_item(
        s, u, request.app.state.buscar_metadados, **dados.model_dump()
    )
    return item


@router.get("/itens", response_model=list[ItemOut], tags=["itens"])
def buscar_itens(s: SessaoDep, q: str = ""):
    return servicos.buscar_itens(s, q)


@router.get("/itens/{item_id}", response_model=ItemDetalheOut, tags=["itens"])
def detalhe_item(item_id: int, s: SessaoDep):
    return ItemDetalheOut.de(servicos.detalhe_item(s, item_id))


@router.patch("/itens/{item_id}", response_model=ItemOut, tags=["itens"])
def editar_item(item_id: int, dados: ItemEdicaoIn, u: LogadoDep, s: SessaoDep):
    return servicos.editar_item(s, u, item_id, **dados.model_dump())


# --- Registros --------------------------------------------------------------


@router.post("/registros", response_model=RegistroOut, status_code=201, tags=["registros"])
def registrar(dados: RegistroIn, u: LogadoDep, s: SessaoDep):
    campos = dados.model_dump(exclude={"item_id"})
    return RegistroOut.de(servicos.registrar(s, u, dados.item_id, **campos))


@router.get("/registros", response_model=list[RegistroOut], tags=["registros"])
def meus_registros(
    u: LogadoDep, s: SessaoDep, status: Status | None = None, topico: str | None = None
):
    return [RegistroOut.de(r) for r in servicos.listar_meus_registros(s, u, status, topico)]


@router.get("/registros/{registro_id}", response_model=RegistroOut, tags=["registros"])
def meu_registro(registro_id: int, u: LogadoDep, s: SessaoDep):
    return RegistroOut.de(servicos.obter_meu_registro(s, u, registro_id))


@router.patch("/registros/{registro_id}", response_model=RegistroOut, tags=["registros"])
def atualizar_registro(registro_id: int, dados: RegistroEdicaoIn, u: LogadoDep, s: SessaoDep):
    campos = dados.model_dump(exclude_unset=True)
    return RegistroOut.de(servicos.atualizar_registro(s, u, registro_id, **campos))


@router.delete("/registros/{registro_id}", status_code=204, tags=["registros"])
def remover_registro(registro_id: int, u: LogadoDep, s: SessaoDep):
    servicos.remover_registro(s, u, registro_id)


# --- Social -----------------------------------------------------------------


@router.get("/usuarios/{username}", response_model=PerfilOut, tags=["social"])
def perfil(username: str, s: SessaoDep):
    return PerfilOut.de(servicos.perfil_publico(s, username))


@router.post("/usuarios/{username}/seguir", status_code=204, tags=["social"])
def seguir(username: str, u: LogadoDep, s: SessaoDep):
    servicos.seguir(s, u, username)


@router.delete("/usuarios/{username}/seguir", status_code=204, tags=["social"])
def deixar_de_seguir(username: str, u: LogadoDep, s: SessaoDep):
    servicos.deixar_de_seguir(s, u, username)


@router.get("/feed", response_model=list[RegistroOut], tags=["social"])
def feed(u: LogadoDep, s: SessaoDep, limite: int = 50):
    return [RegistroOut.de(r) for r in servicos.feed(s, u, min(limite, 100))]
