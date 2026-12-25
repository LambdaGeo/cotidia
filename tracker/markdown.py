"""Markdown das notas: renderizado e sanitizado no servidor (ADR 0020).

Duas camadas de proteção, porque as notas de contexto das coleções públicas aparecem para
outras pessoas (as notas dos registros são sempre privadas, ADR 0105):
1. o markdown-it roda com HTML desligado e sem imagens;
2. o resultado passa pelo nh3, que só deixa uma lista fechada de tags e atributos
   e só links http(s) ou mailto.

O mesmo renderizador serve a exibição e a pré-visualização, então o preview é fiel.
"""

import html
import re

import nh3
from django.utils.safestring import SafeString, mark_safe
from markdown_it import MarkdownIt
from mdit_py_plugins.tasklists import tasklists_plugin

# "breaks": quebra de linha simples vira <br>, então notas antigas (texto puro) não mudam.
_md = (
    MarkdownIt("commonmark", {"html": False, "breaks": True, "linkify": False})
    .enable(["table", "strikethrough"])
    .use(tasklists_plugin)
    # Sem imagens: uma imagem externa numa nota pública revelaria o IP de quem lê.
    .disable("image")
)

_TAGS = {
    "p", "br", "strong", "em", "s", "del", "code", "pre", "blockquote", "hr",
    "ul", "ol", "li", "a", "h1", "h2", "h3", "h4", "h5", "h6",
    "table", "thead", "tbody", "tr", "th", "td", "input",
}
_ATRIBUTOS = {
    "a": {"href", "title"},
    "input": {"type", "checked", "disabled"},  # caixas das checklists, sempre desabilitadas
    "li": {"class"},
    "ul": {"class"},
    "ol": {"start"},
}
_ESQUEMAS = {"http", "https", "mailto"}


def renderizar(texto: str) -> SafeString:
    """Markdown -> HTML seguro para exibir."""
    if not texto:
        return mark_safe("")  # noqa: S308  # nosec B308 B703
    html = _md.render(texto)
    limpo = nh3.clean(
        html,
        tags=_TAGS,
        attributes=_ATRIBUTOS,
        url_schemes=_ESQUEMAS,
        link_rel="noopener nofollow noreferrer",
    )
    # Caixas de checklist só para leitura, mesmo que alguém tente outro tipo de input.
    limpo = re.sub(r"<input(?![^>]*type=\"checkbox\")[^>]*>", "", limpo)
    # Seguro: é a saída do nh3, com lista fechada de tags e atributos (ver acima).
    return mark_safe(limpo)  # noqa: S308  # nosec B308 B703


def resumo(texto: str, limite: int = 160) -> str:
    """Texto puro (sem marcação) para cartões, kanban, tabela e feed."""
    if not texto:
        return ""
    # Tira todas as tags e desfaz as entidades; o template escapa de novo ao exibir.
    # As marcas antigas das anotações (💡 ❓ 📌, antes da ADR 0069) viram separadores.
    texto = re.sub(r"(?m)^\s*[💡❓📌]\s*", "· ", texto)
    # Itens de lista e caixas de tarefa também viram separadores (rodada 43): sem isso, a lista
    # "- [x] Ler - [ ] Anotar" saía como "Ler Anotar", tudo junto.
    texto = re.sub(r"(?m)^[ \t]*(?:[-*+]|\d+[.)])[ \t]+(?:\[([ xX])\][ \t]*)?",
                   lambda m: "· ✓ " if (m.group(1) or "").lower() == "x" else "· ", texto)
    puro = html.unescape(nh3.clean(_md.render(texto), tags=set()))
    puro = puro.lstrip("· ")
    puro = re.sub(r"\s+", " ", puro).strip()
    return puro if len(puro) <= limite else puro[: limite - 1].rstrip() + "…"
