"""A biblioteca inteira em BibTeX e RIS, para Zotero, Mendeley, JabRef e LaTeX (ADR 0121).

Leva todos os itens da pessoa, menos as práticas (um app de idiomas não é obra que se
cita). Os campos bibliográficos são os mesmos do BibTeX da coleção (ADR 0021). Além deles,
os tópicos vão como palavras-chave, que o Zotero lê como etiquetas, e o status como
etiqueta "cotidia:...". As notas não vão: são anotações pessoais em Markdown, que saem
melhor no Markdown das coleções e no JSON."""

from __future__ import annotations

from .colecoes import _campo, _entrada_bibtex, chave_bibtex
from .models import CategoriaVeiculo, Registro, TipoItem

_TIPO_RIS = {
    TipoItem.ARTIGO: "JOUR",
    TipoItem.LIVRO: "BOOK",
    TipoItem.CAPITULO: "CHAP",
    TipoItem.TESE: "THES",
    TipoItem.CURSO: "GEN",
    TipoItem.VIDEO: "VIDEO",
    TipoItem.PALESTRA: "GEN",
    TipoItem.PODCAST: "SOUND",
    TipoItem.DOCUMENTACAO: "ELEC",
    TipoItem.REPOSITORIO: "COMP",
    TipoItem.OUTRO: "GEN",
}


def registros(usuario):
    """Os registros que entram na exportação, em ordem de título."""
    return (Registro.objects.filter(usuario=usuario).exclude(item__tipo=TipoItem.PRATICA)
            .select_related("item__onde", "item__editora")
            .prefetch_related("item__autorias__autor", "topicos")
            .order_by("item__titulo", "id"))


def _etiquetas(r) -> list[str]:
    return sorted(t.nome for t in r.topicos.all()) + [f"cotidia:{r.status}"]


def bibtex(usuario) -> str:
    linhas, usadas = [], set()
    for r in registros(usuario):
        tipo, campos = _entrada_bibtex(r.item)
        campos["keywords"] = ", ".join(_campo(e) for e in _etiquetas(r))
        corpo = ",\n".join(f"  {k} = {{{v}}}" for k, v in campos.items() if v)
        linhas.append(f"@{tipo}{{{chave_bibtex(r.item, usadas)},\n{corpo}\n}}")
    return "\n\n".join(linhas) + ("\n" if linhas else "")


def _linha_ris(tag: str, valor) -> str:
    valor = " ".join(str(valor or "").split())  # RIS é uma linha por campo
    return f"{tag}  - {valor}" if valor else ""


def _ris_item(r) -> list[str]:
    i = r.item
    onde = i.onde.nome if i.onde else ""
    editora = i.editora.nome if i.editora else ""
    evento = i.onde is not None and i.onde.categoria == CategoriaVeiculo.EVENTO
    tipo = "CPAPER" if i.tipo == TipoItem.ARTIGO and evento else _TIPO_RIS.get(i.tipo, "GEN")
    campos = [("TY", tipo), ("TI", i.titulo)]
    campos += [("AU", a.nome_citacao) for a in i.lista_autores]
    campos.append(("PY", i.ano))
    if i.tipo == TipoItem.ARTIGO:
        campos += [("T2", i.titulo_obra or onde) if evento else ("JO", onde), ("PB", editora)]
    elif i.tipo == TipoItem.CAPITULO:
        campos += [("T2", i.titulo_obra), ("PB", editora or onde)]
    elif i.tipo == TipoItem.TESE:
        campos += [("PB", onde), ("M3", i.get_grau_display() if i.grau else "")]
    else:
        campos.append(("PB", editora or onde))
    if i.tipo in (TipoItem.LIVRO, TipoItem.CAPITULO):
        campos += [("ET", i.edicao), ("SN", i.isbn)]
    inicio, _, fim = (i.paginas or "").partition("-")
    campos += [("VL", i.volume), ("IS", i.numero), ("SP", inicio.strip()), ("EP", fim.strip()),
               ("DO", i.doi), ("UR", i.url)]
    campos += [("KW", e) for e in _etiquetas(r)]
    linhas = [linha for tag, valor in campos if (linha := _linha_ris(tag, valor))]
    return linhas + ["ER  - "]  # o fim do registro vai sempre


def ris(usuario) -> str:
    blocos = ["\r\n".join(_ris_item(r)) for r in registros(usuario)]
    return "\r\n\r\n".join(blocos) + ("\r\n" if blocos else "")
