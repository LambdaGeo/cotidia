"""Servidor MCP: as mesmas operações da API, como ferramentas para assistentes de IA.

Cada chamada se autentica com um token pessoal (cabeçalho Authorization: Bearer at_...)
e age como o dono do token. As ferramentas só chamam a camada de serviços, então
valem exatamente as mesmas regras de autorização da API.
"""

from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver import Context, MCPServer
from sqlalchemy.engine import Engine
from sqlmodel import Session

from . import servicos
from .crossref import BuscaMetadados, normalizar_doi
from .esquemas import ItemOut, RegistroOut
from .models import Status, Usuario, Visibilidade

INSTRUCOES = (
    "Academic Tracker guarda o que o usuário estuda (artigos, livros, cursos, vídeos) "
    "com status, notas, avaliação de 0 a 5 e tópicos. Registros são privados por padrão. "
    "Ao atualizar um item, se houver mais de uma opção, pergunte ao usuário qual é."
)


class NaoAutenticado(Exception):
    pass


def _resumo(d: servicos.RegistroDetalhado) -> dict[str, Any]:
    return RegistroOut.de(d).model_dump(mode="json")


def _usuario_da_requisicao(ctx: Context, s: Session) -> Usuario:
    cabecalho = (ctx.headers or {}).get("authorization", "")
    tipo, _, token = cabecalho.partition(" ")
    u = servicos.usuario_por_token_pessoal(s, token) if tipo.lower() == "bearer" else None
    if not u:
        raise NaoAutenticado("token pessoal ausente, inválido ou revogado")
    return u


def criar_servidor_mcp(engine: Engine, buscar: Callable[[], BuscaMetadados]) -> MCPServer:
    mcp = MCPServer("Academic Tracker", instructions=INSTRUCOES)

    def com_usuario(ctx: Context, operacao: Callable[[Session, Usuario], Any]) -> Any:
        with Session(engine) as s:
            return operacao(s, _usuario_da_requisicao(ctx, s))

    @mcp.tool()
    def adicionar_item(
        doi_ou_url: str,
        ctx: Context,
        titulo: str | None = None,
        status: Status = Status.QUERO_ESTUDAR,
        topicos: list[str] | None = None,
        publico: bool = False,
    ) -> dict[str, Any]:
        """Cadastra um item (por DOI ou URL) e o registra para o usuário.
        Com DOI, título e autores vêm do Crossref; com URL, informe o título."""

        def op(s: Session, u: Usuario):
            item, _ = servicos.criar_item(s, u, buscar(), doi_ou_url=doi_ou_url, titulo=titulo)
            vis = Visibilidade.PUBLICO if publico else Visibilidade.PRIVADO
            existente = servicos.meu_registro_do_item(s, u, item.id)
            if existente:
                d = servicos.atualizar_registro(
                    s, u, existente.id, status=status, topicos=topicos, visibilidade=vis
                )
            else:
                d = servicos.registrar(
                    s, u, item.id, status=status, topicos=topicos, visibilidade=vis
                )
            return _resumo(d)

        return com_usuario(ctx, op)

    @mcp.tool()
    def atualizar_registro(
        item: str,
        ctx: Context,
        status: Status | None = None,
        avaliacao: int | None = None,
        notas: str | None = None,
        topicos: list[str] | None = None,
        publico: bool | None = None,
    ) -> dict[str, Any]:
        """Atualiza um registro do usuário. `item` pode ser o id do item, o DOI ou um
        trecho do título. Se o trecho casar com mais de um item, devolve as opções."""

        def op(s: Session, u: Usuario):
            meus = servicos.listar_meus_registros(s, u)
            doi = normalizar_doi(item)
            termo = item.strip().lower()
            candidatos = [
                d
                for d in meus
                if (item.strip().isdigit() and d.item.id == int(item))
                or (doi and d.item.doi == doi)
                or (not doi and termo in d.item.titulo.lower())
            ]
            if not candidatos:
                return {"erro": "nenhum registro seu corresponde a esse item"}
            if len(candidatos) > 1:
                return {
                    "ambiguo": True,
                    "opcoes": [{"item_id": d.item.id, "titulo": d.item.titulo} for d in candidatos],
                }
            vis = None if publico is None else (
                Visibilidade.PUBLICO if publico else Visibilidade.PRIVADO
            )
            d = servicos.atualizar_registro(
                s,
                u,
                candidatos[0].registro.id,
                status=status,
                avaliacao=avaliacao,
                notas=notas,
                topicos=topicos,
                visibilidade=vis,
            )
            return _resumo(d)

        return com_usuario(ctx, op)

    @mcp.tool()
    def listar_meus_itens(
        ctx: Context, status: Status | None = None, topico: str | None = None
    ) -> list[dict[str, Any]]:
        """Lista os registros do próprio usuário, com filtros opcionais."""
        return com_usuario(
            ctx, lambda s, u: [_resumo(d) for d in servicos.listar_meus_registros(s, u, status, topico)]
        )

    @mcp.tool()
    def buscar_catalogo(texto: str, ctx: Context) -> list[dict[str, Any]]:
        """Busca itens no catálogo compartilhado por título, autor ou DOI."""
        return com_usuario(
            ctx,
            lambda s, u: [
                ItemOut.model_validate(i, from_attributes=True).model_dump(mode="json")
                for i in servicos.buscar_itens(s, texto)
            ],
        )

    @mcp.tool()
    def ver_perfil(username: str, ctx: Context) -> dict[str, Any]:
        """Mostra o perfil público de alguém: só registros públicos aparecem."""

        def op(s: Session, u: Usuario):
            p = servicos.perfil_publico(s, username)
            return {
                "username": p.usuario.username,
                "nome": p.usuario.nome,
                "seguidores": p.seguidores,
                "registros": [_resumo(d) for d in p.registros],
            }

        return com_usuario(ctx, op)

    @mcp.tool()
    def atividade_de_quem_sigo(ctx: Context, limite: int = 20) -> list[dict[str, Any]]:
        """Registros públicos recentes das pessoas que o usuário segue."""
        return com_usuario(
            ctx, lambda s, u: [_resumo(d) for d in servicos.feed(s, u, min(limite, 100))]
        )

    return mcp
