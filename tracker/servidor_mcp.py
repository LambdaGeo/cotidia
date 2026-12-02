"""Servidor MCP: as operações do tracker como ferramentas para assistentes de IA.

Cada chamada se autentica com um token pessoal (cabeçalho Authorization: Bearer at_...)
e age como o dono do token. As ferramentas só chamam servicos.py, então valem
exatamente as mesmas regras de autorização das páginas web.

As ferramentas são síncronas de propósito: o SDK as executa numa thread separada,
onde o ORM do Django pode ser usado normalmente.
"""

from collections.abc import Callable
from datetime import date
from typing import Any

from django.db import close_old_connections
from mcp.server.mcpserver import Context, MCPServer

from . import cartoes, colecoes, crossref, estudo, servicos
from .models import (
    Colecao,
    Medida,
    Registro,
    Situacao,
    Status,
    TipoColecao,
    TipoItem,
    Visibilidade,
)

INSTRUCOES = (
    "Academic Tracker guarda o que o usuário estuda (artigos, livros, cursos, vídeos) "
    "com status (quero_estudar, estudando, pausado, concluido; \"abandonei\" = pausado e "
    "arquivado), notas, "
    "avaliação de 0 a 5 e tópicos. Registros são privados por padrão. "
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
            "autores": [a.nome_citacao for a in r.item.lista_autores],
            "onde": r.item.onde.nome if r.item.onde else None,
            "ano": r.item.ano,
            "doi": r.item.doi,
            "isbn": r.item.isbn,
            "url": r.item.url,
        },
        "status": r.status,
        "avaliacao": r.avaliacao,
        "notas": r.notas,
        "visibilidade": r.visibilidade,
        "topicos": [t.nome for t in r.topicos.all()],
        "progresso": ({"onde_parei": r.posicao, "total": r.total, "unidade": r.unidade,
                       "percentual": r.percentual} if r.total or r.posicao is not None else None),
        "iniciado_em": r.iniciado_em.isoformat() if r.iniciado_em else None,
        "concluido_em": r.concluido_em.isoformat() if r.concluido_em else None,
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
        "secoes": [s.nome for s in c.secoes.all()],
        "itens": [
            {"posicao": i + 1, "secao": e.secao.nome if e.secao else None,
             "nota_na_colecao": e.nota, "situacao": e.situacao, **descrever(e.registro)}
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
        tipo: TipoItem | None = None,
        status: Status = Status.QUERO_ESTUDAR,
        topicos: list[str] | None = None,
        publico: bool | None = None,
        colecao: str | None = None,
        nota_na_colecao: str = "",
        autores: list[str] | None = None,
    ) -> dict[str, Any]:
        """Cadastra um item (por DOI, ISBN ou URL) e o registra para o usuário.
        Com ISBN, título, autores, editora, ano e número de páginas vêm da Open Library
        ou do Google Books.
        Com DOI, título, autores, periódico e editora vêm do Crossref. Com link do YouTube,
        título e canal vêm sozinhos, e a plataforma é detectada pelo endereço. Nos demais
        links, informe o título, o tipo (artigo, livro, capitulo, tese (inclui dissertação), curso,
        video, palestra, podcast, documentacao, repositorio, outro) e, se souber, os
        `autores` ("Sobrenome, Nome", um por item da lista).
        Se o usuário já tinha o item, devolve o registro existente sem alterá-lo.
        Sem `publico`, vale a visibilidade padrão escolhida pelo usuário.
        Opcional: `colecao` (id ou nome) para já colocar o item numa coleção."""

        def op(u):
            r, criado = servicos.adicionar(
                u,
                doi_ou_url,
                titulo=titulo,
                tipo=tipo,
                status=status,
                visibilidade=_visibilidade(publico),
                topicos=topicos,
                autores=autores,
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
        onde_parei: int | None = None,
        total: int | None = None,
        medida: Medida | None = None,
    ) -> dict[str, Any]:
        """Atualiza um registro do usuário. `item` pode ser o id do item, o DOI ou um
        trecho do título. Se o trecho casar com mais de um item, devolve as opções.
        `notas` substitui o texto inteiro das notas. `onde_parei` e `total` medem o
        progresso na unidade do tipo (páginas de livro, aulas de curso, minutos de
        vídeo…). `medida` troca a unidade: "percentual" para e-books (total 100),
        "posicoes" (Kindle), "capitulos" etc. As datas de início e conclusão são preenchidas
        pela mudança de status."""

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
                **({"posicao": onde_parei} if onde_parei is not None else {}),
                **({"total": total} if total is not None else {}),
                **({"medida": medida} if medida is not None else {}),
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
                {"id": i.id, "titulo": i.titulo, "tipo": i.tipo,
                 "autores": [a.nome_citacao for a in i.lista_autores],
                 "onde": i.onde.nome if i.onde else None,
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
    def corrigir_item(
        item: str,
        ctx: Context,
        titulo: str | None = None,
        tipo: TipoItem | None = None,
        autores: list[str] | None = None,
        ano: int | None = None,
        url: str | None = None,
        onde: str | None = None,
        editora: str | None = None,
        volume: str | None = None,
        numero: str | None = None,
        paginas: str | None = None,
        edicao: str | None = None,
    ) -> dict[str, Any]:
        """Atualiza ou completa os dados de um item do catálogo. Só funciona para itens
        que o próprio usuário cadastrou. `autores` substitui a lista inteira ("Sobrenome, Nome").
        `onde` é o periódico, evento, plataforma (YouTube, Coursera…) ou instituição;
        nomes já cadastrados são reaproveitados, sem criar variações."""

        def op(u):
            r = _um_registro(u, item)
            if isinstance(r, dict):
                return r
            i = r.item

            def ou(novo, atual):
                return novo if novo is not None else atual

            try:
                servicos.editar_item(
                    u, i.id,
                    titulo=ou(titulo, i.titulo), tipo=tipo or i.tipo,
                    autores=autores,  # None mantém os atuais
                    ano=ou(ano, i.ano), url=ou(url, i.url),
                    onde=ou(onde, i.onde.nome if i.onde else ""),
                    onde_categoria=i.onde.categoria if (i.onde and onde is None) else "",
                    editora=ou(editora, i.editora.nome if i.editora else ""),
                    titulo_obra=i.titulo_obra,
                    volume=ou(volume, i.volume), numero=ou(numero, i.numero),
                    paginas=ou(paginas, i.paginas), edicao=ou(edicao, i.edicao),
                )
            except servicos.Proibido as e:
                return {"erro": str(e)}
            r.item.refresh_from_db()
            return descrever(r)

        return _com_usuario(ctx, op)

    @mcp.tool()
    def listar_colecoes(ctx: Context) -> list[dict[str, Any]]:
        """Lista as coleções do usuário (trilhas de estudo e projetos)."""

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
        notas de contexto, situação de cada recurso no projeto e progresso."""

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
        'projeto' = recursos de um trabalho (artigo, TCC, dissertação, software,
        disciplina), com situação avaliando, em_uso ou descartada."""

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
        secao: str | None = None,
    ) -> dict[str, Any]:
        """Põe um item que já está na lista do usuário numa coleção (ou atualiza a nota, a
        situação e a seção, se já estiver lá). `item`: id, DOI ou trecho do título.
        `secao`: nome da seção dentro da coleção (criada se não existir)."""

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
            if secao:
                colecoes.mudar_secao(u, e.id, colecoes.criar_secao(u, c.id, secao).id)
            return _descrever_colecao(c, u)

        return _com_usuario(ctx, op)

    def _um_registro(u, item: str):
        regs = _registros_por_referencia(u, item)
        if len(regs) == 1:
            return regs[0]
        if not regs:
            return {"erro": "nenhum item seu corresponde"}
        return {"ambiguo": True,
                "opcoes": [{"item_id": r.item.id, "titulo": r.item.titulo} for r in regs]}

    def _progresso_do_item(r) -> dict[str, Any]:
        if not r.total:
            return {}
        minutos = estudo.minutos_por_registro(r.usuario).get(r.id, 0)
        p = estudo.previsao(r, minutos)
        return {"item_progresso": {
            "onde_parei": r.posicao, "total": r.total, "unidade": r.unidade,
            "percentual": r.percentual,
            "faltam": p.restante if p else 0,
            "minutos_restantes_estimados": p.minutos if p else None,
            "termino_estimado": p.termino.isoformat() if p and p.termino else None,
        }}

    def _resumo_progresso(u) -> dict[str, Any]:
        o = estudo.ofensiva(u)
        s = o.semana_atual
        return {
            "ofensiva_semanas": o.semanas,
            "meta": {"tipo": s.meta.tipo, "valor": s.meta.valor},
            "semana_atual": {"inicio": s.inicio.isoformat(), "dias": s.dias,
                             "minutos": s.minutos, "cumprida": s.cumprida},
        }

    @mcp.tool()
    def registrar_estudo(
        item: str,
        minutos: int,
        ctx: Context,
        nota: str = "",
        data: date | None = None,
        parei_em: int | None = None,
    ) -> dict[str, Any]:
        """Registra uma sessão de estudo já feita (ex.: "estudei 40 min o artigo do Tomlin,
        parei na página 30"). `item`: id, DOI ou trecho do título. `data` padrão: hoje.
        `parei_em`: onde parou, na unidade do item (página, aula…)."""

        def op(u):
            r = _um_registro(u, item)
            if isinstance(r, dict):
                return r
            s = estudo.registrar_sessao(u, r.id, minutos, data, nota, posicao=parei_em)
            r.refresh_from_db()
            return {"registrado": {"item": r.item.titulo, "minutos": s.minutos,
                                   "data": s.data.isoformat()},
                    **_progresso_do_item(r), **_resumo_progresso(u)}

        return _com_usuario(ctx, op)

    @mcp.tool()
    def iniciar_estudo(item: str, ctx: Context, foco: bool = False) -> dict[str, Any]:
        """Liga o cronômetro num item ("vou começar a ler X agora"). foco=True começa um
        bloco de 25 min (Pomodoro), com pausa de 5 sugerida no fim."""

        def op(u):
            r = _um_registro(u, item)
            if isinstance(r, dict):
                return r
            c = estudo.iniciar_cronometro(u, r.id, foco=foco)
            return {"cronometro": {"item": r.item.titulo, "inicio": c.inicio.isoformat(),
                                   "foco_minutos": c.foco_minutos}}

        return _com_usuario(ctx, op)

    @mcp.tool()
    def pausar_estudo(ctx: Context, continuar: bool = False) -> dict[str, Any]:
        """Pausa o cronômetro ("vou fazer uma pausa") ou retoma com continuar=True
        ("voltei"). O tempo pausado não conta."""

        def op(u):
            c = (estudo.retomar_cronometro if continuar else estudo.pausar_cronometro)(u)
            if not c:
                return {"aviso": "nenhum cronômetro ligado"}
            return {"cronometro": {"item": c.registro.item.titulo, "pausado": c.pausado,
                                   "minutos_ate_agora": c.segundos() // 60}}

        return _com_usuario(ctx, op)

    @mcp.tool()
    def parar_estudo(ctx: Context, nota: str = "", parei_em: int | None = None
                     ) -> dict[str, Any]:
        """Desliga o cronômetro e grava a sessão ("terminei, parei na página 80")."""

        def op(u):
            s = estudo.parar_cronometro(u, nota, posicao=parei_em)
            if not s:
                return {"aviso": "nenhum cronômetro ligado, ou menos de 1 minuto"}
            s.registro.refresh_from_db()
            return {"registrado": {"item": s.registro.item.titulo, "minutos": s.minutos},
                    **_progresso_do_item(s.registro), **_resumo_progresso(u)}

        return _com_usuario(ctx, op)

    def _descrever_cartao(c) -> dict[str, Any]:
        return {"id": c.id, "frente": c.frente, "significado": c.verso, "exemplo": c.exemplo,
                "referencia": c.referencia,
                "item": c.registro.item.titulo if c.registro else None,
                "topicos": [t.nome for t in c.topicos.all()],
                "criado_em": c.criado_em.isoformat()}

    @mcp.tool()
    def guardar_cartao(
        frente: str,
        ctx: Context,
        significado: str = "",
        exemplo: str = "",
        item: str | None = None,
        referencia: str = "",
        topicos: list[str] | None = None,
    ) -> dict[str, Any]:
        """Guarda algo que o usuário aprendeu: uma expressão ("break the ice"), um termo,
        um trecho de livro. `significado`: tradução ou definição; `exemplo`: uma frase de
        uso (de preferência a da conversa); `item`: de onde veio (id, DOI ou trecho do
        título de um item do usuário); `referencia`: página, minuto, lição. Se a mesma
        frente já existe, devolve o cartão existente sem alterá-lo."""

        def op(u):
            registro_id = None
            if item:
                r = _um_registro(u, item)
                if isinstance(r, dict):
                    return r
                registro_id = r.id
            res = cartoes.guardar(u, frente, significado, exemplo, registro_id=registro_id,
                                  referencia=referencia, topicos=topicos)
            return {"ja_existia": not res.criado, **_descrever_cartao(res.cartao)}

        return _com_usuario(ctx, op)

    @mcp.tool()
    def buscar_cartoes(ctx: Context, texto: str = "", topico: str = "",
                       limite: int = 50) -> list[dict[str, Any]]:
        """Busca nos cartões do usuário (frente, significado e exemplo), por exemplo para
        revisar as expressões de inglês ou montar um exercício com elas."""
        return _com_usuario(ctx, lambda u: [
            _descrever_cartao(c)
            for c in cartoes.listar(u, texto, topico=topico)[:max(1, min(limite, 200))]])

    @mcp.tool()
    def meu_progresso(ctx: Context) -> dict[str, Any]:
        """Ofensiva (semanas seguidas cumprindo a meta), semana atual e onde foi o tempo."""

        def op(u):
            p = estudo.painel(u)
            return {
                **_resumo_progresso(u),
                "total_minutos": p.total_minutos,
                "ultimas_semanas": [{"inicio": s.inicio.isoformat(), "minutos": s.minutos,
                                     "cumprida": s.cumprida} for s in p.semanas],
                "por_item": [{"item": t, "minutos": m} for t, _, m in p.por_item],
                "por_topico": [{"topico": t, "minutos": m} for t, m in p.por_topico],
            }

        return _com_usuario(ctx, op)

    return mcp
