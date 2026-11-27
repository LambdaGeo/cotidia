"""Tabelas do banco.

Decisão central: Item é o catálogo, compartilhado por todos; Registro é a relação
pessoal de um usuário com um item (status, notas, avaliação, visibilidade).
"""

from datetime import UTC, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel, UniqueConstraint


def agora() -> datetime:
    return datetime.now(UTC)


class Status(StrEnum):
    QUERO_ESTUDAR = "quero_estudar"
    ESTUDANDO = "estudando"
    CONCLUIDO = "concluido"


class Visibilidade(StrEnum):
    PRIVADO = "privado"
    PUBLICO = "publico"


class TipoItem(StrEnum):
    ARTIGO = "artigo"
    LIVRO = "livro"
    CURSO = "curso"
    VIDEO = "video"
    OUTRO = "outro"


class Usuario(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    nome: str
    bio: str = ""
    senha_hash: str
    criado_em: datetime = Field(default_factory=agora)


class TokenPessoal(SQLModel, table=True):
    """Token para o servidor MCP. Guardamos só o hash; o valor aparece uma vez."""

    id: int | None = Field(default=None, primary_key=True)
    usuario_id: int = Field(foreign_key="usuario.id", index=True)
    nome: str
    token_hash: str = Field(unique=True, index=True)
    revogado: bool = False
    criado_em: datetime = Field(default_factory=agora)


class Item(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    tipo: TipoItem = TipoItem.OUTRO
    titulo: str
    autores: str = ""
    ano: int | None = None
    doi: str | None = Field(default=None, unique=True, index=True)
    url: str | None = None
    criado_por: int = Field(foreign_key="usuario.id")
    criado_em: datetime = Field(default_factory=agora)


class Registro(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("usuario_id", "item_id"),)

    id: int | None = Field(default=None, primary_key=True)
    usuario_id: int = Field(foreign_key="usuario.id", index=True)
    item_id: int = Field(foreign_key="item.id", index=True)
    status: Status = Status.QUERO_ESTUDAR
    avaliacao: int | None = Field(default=None, ge=0, le=5)
    notas: str = ""
    visibilidade: Visibilidade = Visibilidade.PRIVADO
    atualizado_em: datetime = Field(default_factory=agora, index=True)


class Topico(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    nome: str = Field(unique=True, index=True)


class RegistroTopico(SQLModel, table=True):
    registro_id: int = Field(foreign_key="registro.id", primary_key=True)
    topico_id: int = Field(foreign_key="topico.id", primary_key=True)


class Seguir(SQLModel, table=True):
    seguidor_id: int = Field(foreign_key="usuario.id", primary_key=True)
    seguido_id: int = Field(foreign_key="usuario.id", primary_key=True)
    criado_em: datetime = Field(default_factory=agora)
