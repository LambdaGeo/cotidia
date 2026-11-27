"""Servidor MCP: as operações do tracker como ferramentas para assistentes de IA.

Cada chamada se autentica com um token pessoal (cabeçalho Authorization: Bearer at_...)
e age como o dono do token. As ferramentas só chamam servicos.py, então valem
exatamente as mesmas regras de autorização das páginas web.

As ferramentas são síncronas de propósito: o SDK as executa numa thread separada,
onde o ORM do Django pode ser usado normalmente.
"""

from collections.abc import Callable
from typing import Any

from django.db import close_old_connections
from mcp.server.mcpserver import Context, MCPServer

from . import colecoes, crossref, servicos
from .models import Colecao, Registro, Situacao, Status, TipoColecao, Visibilidade

INSTRUCOES = (
    "Academic Tracker guarda o que o usuário estuda (artigos, livros, cursos, vídeos) "
    "com status, notas, avaliação de 0 a 5 e tópicos. Registros são privados por padrão. "
    "Ao atualizar um item, se houver mais de uma opção, pergunte ao usuário qual é."
)


class NaoAutenticado(Exception):
    pass


def descrever(r: Registro) -> dict[str, Any]:
    return {
        "registro_id": r.id,
        "username": r.usuario.username,
        "item": {
            "id": r.item.id,
            "titulo": r.item.titulo,
            "tipo": r.item.tipo,
            "autores": r.item.autores,
            "ano": r.item.ano,
            "doi": r.item.doi,
            "url": r.item.url,
        },
        "status": r.status,
        "avaliacao": r.avaliacao,
        "notas": r.notas,
        "visibilidade": r.visibilidade,
        "topicos": [t.nome for t in r.topicos.all()],
        "atualizado_em": r.atualizado_em.isoformat(),
    }


def _usuario(ctx: Context):
    cabecalho = (ctx.headers or {}).get("authorization", "")
    tipo, _, token = cabecalho.partition(" ")
    u = servicos.usuario_por_token(token) if tipo.lower() == "bearer" and token else None
    if not u:
        raise NaoAutenticado("token pessoal ausente, inválido ou revogado")
    return u


def _com_usuario(ctx: Context, operacao: Callable[[Any], Any]) -> Any:
    close_old_connections()
    try:
        return operacao(_usuario(ctx))
    finally:
        close_old_connections()


def _visibilidade(publico: bool | None) -> str | None:
    if publico is None:
        return None
    return Visibilidade.PUBLICO if publico else Visibilidade.PRIVADO


def _registros_por_referencia(usuario, ref: str) -> list[Registro]:
    """Registros do usuário cujo item casa com um id, um DOI ou um trecho do título."""
    qs = servicos.meus_registros(usuario)
    doi = crossref.normalizar_doi(ref)
    if ref.strip().isdigit():
        return list(qs.filter(item_id=int(ref)))
    if doi:
        return list(qs.filter(item__doi=doi))
    return list(qs.filter(item__titulo__icontains=ref.strip()))


def _minha_colecao(usuario, ref: str) -> Colecao | dict[str, Any]:
    """Resolve uma coleção do usuário por id ou trecho do nome."""
    qs = colecoes.minhas_colecoes(usuario)
    achadas = list(qs.filter(id=int(ref)) if ref.strip().isdigit()
                   else qs.filter(nome__icontains=ref.strip()))
    if len(achadas) == 1:
        return achadas[0]
    if not achadas:
        return {"erro": f"nenhuma coleção sua corresponde a '{ref}'"}
    return {"ambiguo": True, "opcoes": [{"id": c.id, "nome": c.nome} for c in achadas]}


def _descrever_colecao(c: Colecao, leitor) -> dict[str, Any]:
    entradas = colecoes.entradas_visiveis(c, leitor)
    p = colecoes.progresso(entradas)
    return {
        "colecao_id": c.id,
        "nome": c.nome,
        "tipo": c.tipo,
        "visibilidade": c.visibilidade,
        "descricao": c.descricao,
        "progresso": {"concluidos": p.concluidos, "total": p.total},
        "itens": [
            {"posicao": i + 1, "nota_na_colecao": e.nota, "situacao": e.situacao,
             **descrever(e.registro)}
            for i, e in enumerate(entradas)
        ],
    }


def criar_servidor_mcp() -> MCPServer:
    mcp = MCPServer("Academic Tracker", instructions=INSTRUCOES)

    @mcp.tool()
    def adicionar_item(
        doi_ou_url: str,
        ctx: Context,
        titulo: str = "",
        status: Status = Status.QUERO_ESTUDAR,
        topicos: list[str] | None = None,
        publico: bool = False,
        colecao: str | None = None,
        nota_na_colecao: str = "",
    ) -> dict[str, Any]:
        """Cadastra um item (por DOI ou URL) e o registra para o usuário.
        Com DOI, título e autores vêm do Crossref; com URL, informe o título.
        Se o usuário já tinha o item, devolve o registro existente sem alterá-lo.
        Opcional: `colecao` (id ou nome) para já colocar o item numa coleção."""

        def op(u):
            r, criado = servicos.adicionar(
                u,
                doi_ou_url,
                titulo=titulo,
                status=status,
                visibilidade=_visibilidade(publico),
                topicos=topicos,
            )
            resposta = {"ja_existia": not criado, **descrever(r)}
            if colecao:
                c = _minha_colecao(u, colecao)
                if isinstance(c, dict):
                    return {**resposta, "colecao": c}
                colecoes.adicionar_a_colecao(u, c.id, r.id, nota_na_colecao)
                resposta["colecao"] = c.nome
            return resposta

        return _com_usuario(ctx, op)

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
        trecho do título. Se o trecho casar com mais de um item, devolve as opções.
        `notas` substitui o texto inteiro das notas."""

        def op(u):
            candidatos = _registros_por_referencia(u, item)
            if not candidatos:
                return {"erro": "nenhum registro seu corresponde a esse item"}
            if len(candidatos) > 1:
                return {
                    "ambiguo": True,
                    "opcoes": [{"item_id": r.item.id, "titulo": r.item.titulo} for r in candidatos],
                }
            r = servicos.atualizar_registro(
                u,
                candidatos[0].id,
                status=status,
                avaliacao=avaliacao,
                notas=notas,
                topicos=topicos,
                visibilidade=_visibilidade(publico),
            )
            return descrever(r)

        return _com_usuario(ctx, op)

    @mcp.tool()
    def listar_meus_itens(
        ctx: Context, status: Status | None = None, topico: str | None = None
    ) -> list[dict[str, Any]]:
        """Lista os registros do próprio usuário, com filtros opcionais."""
        return _com_usuario(
            ctx, lambda u: [descrever(r) for r in servicos.meus_registros(u, status, topico)]
        )

    @mcp.tool()
    def buscar_catalogo(texto: str, ctx: Context) -> list[dict[str, Any]]:
        """Busca itens no catálogo compartilhado por título, autor ou DOI."""

        def op(u):
            return [
                {"id": i.id, "titulo": i.titulo, "tipo": i.tipo, "autores": i.autores,
                 "ano": i.ano, "doi": i.doi, "url": i.url}
                for i in servicos.buscar_itens(texto)
            ]

        return _com_usuario(ctx, op)

    @mcp.tool()
    def ver_perfil(username: str, ctx: Context) -> dict[str, Any]:
        """Mostra o perfil público de alguém: só registros públicos aparecem."""

        def op(u):
            p = servicos.perfil_publico(username)
            return {
                "username": p.usuario.username,
                "nome": p.usuario.get_full_name(),
                "seguidores": p.seguidores,
                "registros": [descrever(r) for r in p.registros],
            }

        return _com_usuario(ctx, op)

    @mcp.tool()
    def atividade_de_quem_sigo(ctx: Context, limite: int = 20) -> list[dict[str, Any]]:
        """Registros públicos recentes das pessoas que o usuário segue."""
        return _com_usuario(
            ctx, lambda u: [descrever(r) for r in servicos.feed(u, min(limite, 100))]
        )

    @mcp.tool()
    def listar_colecoes(ctx: Context) -> list[dict[str, Any]]:
        """Lista as coleções do usuário (trilhas de estudo e projetos de escrita)."""

        def op(u):
            return [
                {"colecao_id": c.id, "nome": c.nome, "tipo": c.tipo,
                 "visibilidade": c.visibilidade, "itens": c.entradas.count()}
                for c in colecoes.minhas_colecoes(u)
            ]

        return _com_usuario(ctx, op)

    @mcp.tool()
    def ver_colecao(colecao: str, ctx: Context) -> dict[str, Any]:
        """Mostra uma coleção do usuário (id ou trecho do nome) com seus itens em ordem,
        notas de contexto, situação das referências e progresso."""

        def op(u):
            c = _minha_colecao(u, colecao)
            return c if isinstance(c, dict) else _descrever_colecao(c, u)

        return _com_usuario(ctx, op)

    @mcp.tool()
    def criar_colecao(
        nome: str,
        ctx: Context,
        tipo: TipoColecao = TipoColecao.TRILHA,
        descricao: str = "",
        publica: bool = False,
    ) -> dict[str, Any]:
        """Cria uma coleção. tipo 'trilha' = plano de estudo em ordem;
        'projeto' = referências de um artigo, TCC ou dissertação."""

        def op(u):
            c = colecoes.criar_colecao(u, nome, tipo, descricao, _visibilidade(publica))
            return _descrever_colecao(c, u)

        return _com_usuario(ctx, op)

    @mcp.tool()
    def adicionar_a_colecao(
        colecao: str,
        item: str,
        ctx: Context,
        nota: str = "",
        situacao: Situacao | None = None,
    ) -> dict[str, Any]:
        """Põe um item que já está na lista do usuário numa coleção (ou atualiza a nota e a
        situação, se já estiver lá). `item`: id, DOI ou trecho do título."""

        def op(u):
            c = _minha_colecao(u, colecao)
            if isinstance(c, dict):
                return c
            regs = _registros_por_referencia(u, item)
            if len(regs) != 1:
                return {"erro": "nenhum item seu corresponde"} if not regs else {
                    "ambiguo": True,
                    "opcoes": [{"item_id": r.item.id, "titulo": r.item.titulo} for r in regs],
                }
            e = colecoes.adicionar_a_colecao(u, c.id, regs[0].id)
            colecoes.atualizar_entrada(u, e.id, nota=nota or None, situacao=situacao)
            return _descrever_colecao(c, u)

        return _com_usuario(ctx, op)

    return mcp
