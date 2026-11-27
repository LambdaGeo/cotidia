"""Formatos de entrada e saída da API."""

from datetime import datetime

from pydantic import BaseModel, Field

from .models import Status, TipoItem, Visibilidade
from .servicos import DetalheItem, Perfil, RegistroDetalhado


class CadastroIn(BaseModel):
    username: str
    nome: str
    senha: str = Field(min_length=8)


class LoginIn(BaseModel):
    username: str
    senha: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UsuarioOut(BaseModel):
    username: str
    nome: str
    bio: str


class TokenPessoalIn(BaseModel):
    nome: str = "mcp"


class TokenPessoalOut(BaseModel):
    id: int
    nome: str
    token: str = Field(description="Mostrado uma única vez. Guarde-o agora.")


class ItemIn(BaseModel):
    doi_ou_url: str | None = None
    titulo: str | None = None
    tipo: TipoItem | None = None
    autores: str | None = None
    ano: int | None = None


class ItemEdicaoIn(BaseModel):
    titulo: str | None = None
    tipo: TipoItem | None = None
    autores: str | None = None
    ano: int | None = None
    url: str | None = None


class ItemOut(BaseModel):
    id: int
    tipo: TipoItem
    titulo: str
    autores: str
    ano: int | None
    doi: str | None
    url: str | None


class ItemDetalheOut(ItemOut):
    media_avaliacao: float | None
    num_avaliacoes: int

    @classmethod
    def de(cls, d: DetalheItem) -> "ItemDetalheOut":
        return cls(
            **d.item.model_dump(include=set(ItemOut.model_fields)),
            media_avaliacao=d.media_avaliacao,
            num_avaliacoes=d.num_avaliacoes,
        )


class RegistroIn(BaseModel):
    item_id: int
    status: Status = Status.QUERO_ESTUDAR
    avaliacao: int | None = Field(default=None, ge=0, le=5)
    notas: str = ""
    visibilidade: Visibilidade = Visibilidade.PRIVADO
    topicos: list[str] = []


class RegistroEdicaoIn(BaseModel):
    status: Status | None = None
    avaliacao: int | None = Field(default=None, ge=0, le=5)
    notas: str | None = None
    visibilidade: Visibilidade | None = None
    topicos: list[str] | None = None


class RegistroOut(BaseModel):
    id: int
    username: str
    item: ItemOut
    status: Status
    avaliacao: int | None
    notas: str
    visibilidade: Visibilidade
    topicos: list[str]
    atualizado_em: datetime

    @classmethod
    def de(cls, d: RegistroDetalhado) -> "RegistroOut":
        r = d.registro
        return cls(
            id=r.id,
            username=d.username,
            item=ItemOut.model_validate(d.item, from_attributes=True),
            status=r.status,
            avaliacao=r.avaliacao,
            notas=r.notas,
            visibilidade=r.visibilidade,
            topicos=d.topicos,
            atualizado_em=r.atualizado_em,
        )


class PerfilOut(BaseModel):
    usuario: UsuarioOut
    seguidores: int
    seguindo: int
    registros: list[RegistroOut]

    @classmethod
    def de(cls, p: Perfil) -> "PerfilOut":
        return cls(
            usuario=UsuarioOut.model_validate(p.usuario, from_attributes=True),
            seguidores=p.seguidores,
            seguindo=p.seguindo,
            registros=[RegistroOut.de(r) for r in p.registros],
        )
