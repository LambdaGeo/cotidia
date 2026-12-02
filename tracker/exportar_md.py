"""Coleções em Markdown portátil: abre bem no GitHub, no MkDocs e no Obsidian (ADR 0019).
Só exportação; para reimportar, use o JSON (ADR 0018)."""

from __future__ import annotations

import io
import re
import zipfile

from . import colecoes
from .models import Colecao, Situacao, Status

_PROIBIDOS = re.compile(r'[\\/:*?"<>|#^\[\]]')


def nome_de_arquivo(nome: str, usados: set[str]) -> str:
    base = re.sub(r"\s+", " ", _PROIBIDOS.sub(" ", nome)).strip(" .")[:100] or "colecao"
    candidato, n = base, 2
    while candidato.lower() in usados:
        candidato, n = f"{base} {n}", n + 1
    usados.add(candidato.lower())
    return f"{candidato}.md"


def _escapar(texto: str) -> str:
    return re.sub(r"([\[\]\\*_`])", r"\\\1", texto)


def _url(url: str) -> str:
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def _recuar(texto: str) -> str:
    linhas = texto.strip().splitlines()
    return "\n".join(("  " + linha) if linha.strip() else "" for linha in linhas)


def _referencia(item) -> str:
    titulo = f"[{_escapar(item.titulo)}]({_url(item.url)})" if item.url else _escapar(item.titulo)
    partes = [f"**{titulo}**"]
    detalhes = []
    if item.autores:
        detalhes.append(_escapar(item.autores) + (f" ({item.ano})" if item.ano else ""))
    elif item.ano:
        detalhes.append(str(item.ano))
    if item.onde:
        detalhes.append(f"*{_escapar(item.onde.nome)}*")
    if detalhes:
        partes.append(" — " + ". ".join(detalhes))
    return "".join(partes)


def _linha(entrada, eh_projeto: bool, dono: bool) -> str:
    r = entrada.registro
    if eh_projeto:
        inicio = f"- {_referencia(r.item)} · {entrada.get_situacao_display()}"
    else:
        marca = "x" if r.status == Status.CONCLUIDO else " "
        inicio = f"- [{marca}] {_referencia(r.item)}"
        if r.total and r.status != Status.CONCLUIDO:
            inicio += f" · {r.posicao or 0}/{r.total} {r.unidade}"
    blocos = [inicio]
    if entrada.nota.strip():
        blocos.append(_recuar(entrada.nota))
    if dono and r.notas.strip():
        blocos.append(_recuar("**Minhas notas**\n\n" + r.notas))
    if dono:
        diario = [s for s in r.sessoes.order_by("data", "id") if s.nota.strip()]
        if diario:
            texto = "\n\n".join(f"*{s.data:%d/%m/%Y}*\n\n{s.nota.strip()}" for s in diario)
            blocos.append(_recuar("**Anotações das sessões**\n\n" + texto))
    return "\n\n".join(blocos)


def colecao_markdown(colecao: Colecao, leitor) -> str:
    """Visitantes de uma coleção pública veem só os itens públicos, sem notas pessoais."""
    dono = leitor == colecao.usuario
    entradas = colecoes.entradas_visiveis(colecao, leitor)
    linhas = [f"# {colecao.nome}", ""]
    if colecao.descricao.strip():
        linhas += [colecao.descricao.strip(), ""]
    if colecao.eh_projeto:
        ativas = entradas.exclude(situacao=Situacao.DESCARTADA)
        linhas += [f"*Projeto · {ativas.count()} recursos*", ""]
    else:
        ativas = entradas
        p = colecoes.progresso(entradas)
        linhas += [f"*Trilha · {p.concluidos} de {p.total} concluídos ({p.percentual}%)*", ""]
    for g in colecoes.agrupar(colecao, ativas, incluir_vazias=False):
        if g.secao:
            linhas += [f"## {g.secao.nome}", ""]
        linhas += ["\n\n".join(_linha(e, colecao.eh_projeto, dono) for e in g.entradas), ""]
    if colecao.eh_projeto:
        descartadas = entradas.filter(situacao=Situacao.DESCARTADA)
        if descartadas.exists():
            linhas += ["## Descartados", ""]
            linhas += ["\n\n".join(_linha(e, True, dono) for e in descartadas), ""]
    linhas += ["---", "", f"*Exportado do Academic Tracker · @{colecao.usuario.username}*", ""]
    return "\n".join(linhas)


def colecoes_zip(lista: list[Colecao], leitor) -> bytes:
    buffer = io.BytesIO()
    usados = {"index"}
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        indice = ["# Coleções", ""]
        for c in lista:
            arquivo = nome_de_arquivo(c.nome, usados)
            z.writestr(arquivo, colecao_markdown(c, leitor))
            indice.append(f"- [{_escapar(c.nome)}]({_url(arquivo)}) · {c.get_tipo_display()}")
        z.writestr("index.md", "\n".join(indice) + "\n")
    return buffer.getvalue()
