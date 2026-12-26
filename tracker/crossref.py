"""Busca de metadados por DOI no Crossref."""

from dataclasses import dataclass
from typing import Protocol

import httpx

from . import __version__
from .models import TipoItem

_TIPOS = {
    "journal-article": TipoItem.ARTIGO,
    "proceedings-article": TipoItem.ARTIGO,
    "posted-content": TipoItem.ARTIGO,
    "book": TipoItem.LIVRO,
    "monograph": TipoItem.LIVRO,
    "book-chapter": TipoItem.CAPITULO,
    "book-section": TipoItem.CAPITULO,
    "edited-book": TipoItem.LIVRO,
    "reference-book": TipoItem.LIVRO,
    # O Crossref não distingue mestrado de doutorado: assumimos tese, corrigível depois.
    "dissertation": TipoItem.TESE,
}


@dataclass
class ReferenciaCitada:
    """Uma obra da lista de referências que a editora depositou no Crossref (ADR 0126)."""

    doi: str = ""  # normalizado, ou vazio
    texto: str = ""  # a referência para ler, montada do que veio


@dataclass
class Metadados:
    titulo: str
    autores: list[tuple[str, str]]  # (nome, sobrenome), na ordem da publicação
    ano: int | None
    tipo: str
    url: str
    onde: str = ""  # periódico, evento ou instituição
    onde_categoria: str = ""
    editora: str = ""
    titulo_obra: str = ""  # livro ou anais, para capítulos e artigos de evento
    volume: str = ""
    numero: str = ""
    paginas: str = ""
    edicao: str = ""
    # None: o Crossref não mandou a lista (a editora não depositou); [] também é possível.
    referencias: list[ReferenciaCitada] | None = None


class BuscaMetadados(Protocol):
    def __call__(self, doi: str) -> Metadados | None: ...


def normalizar_doi(texto: str) -> str | None:
    """Aceita '10.x/y', 'doi:10.x/y' ou 'https://doi.org/10.x/y'."""
    t = texto.strip()
    for prefixo in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:"):
        if t.lower().startswith(prefixo):
            t = t[len(prefixo):]
    return t.lower() if t.startswith("10.") and "/" in t else None


def buscar_no_crossref(doi: str) -> Metadados | None:
    """Nunca levanta exceção: se o Crossref falhar, o item é salvo com os dados informados."""
    try:
        r = httpx.get(
            f"https://api.crossref.org/works/{doi}",
            timeout=5.0,
            headers={"User-Agent": f"Cotidia/{__version__} (https://github.com/lambdageo/cotidia)"},
        )
        r.raise_for_status()
        m = r.json()["message"]
    except (httpx.HTTPError, KeyError, ValueError):
        return None
    autores = [
        (a.get("given", "").strip(), (a.get("family") or a.get("name") or "").strip())
        for a in m.get("author", [])
        if a.get("family") or a.get("name")
    ]
    partes = m.get("issued", {}).get("date-parts", [[None]])
    tipo_cr = m.get("type", "")
    container = (m.get("container-title") or [""])[0]
    onde, categoria, obra = "", "", ""
    if tipo_cr == "journal-article":
        onde, categoria = container, "periodico"
    elif tipo_cr == "proceedings-article":
        onde, categoria, obra = (m.get("event") or {}).get("name") or container, "evento", container
    elif tipo_cr in ("book-chapter", "book-section"):
        obra = container
    elif tipo_cr == "dissertation":
        onde = ((m.get("institution") or [{}])[0]).get("name", "")
        categoria = "instituicao"
    return Metadados(
        titulo=(m.get("title") or ["(sem título)"])[0],
        autores=autores,
        ano=partes[0][0] if partes and partes[0] else None,
        tipo=_TIPOS.get(tipo_cr, TipoItem.OUTRO),
        url=m.get("URL") or f"https://doi.org/{doi}",
        onde=onde,
        onde_categoria=categoria,
        editora=m.get("publisher", ""),
        titulo_obra=obra,
        volume=str(m.get("volume", "")),
        numero=str(m.get("issue", "")),
        paginas=str(m.get("page", "")),
        edicao=str(m.get("edition-number", "")),
        referencias=referencias_do_json(m),
    )


MAX_REFERENCIAS = 500


def _texto_da_referencia(r: dict) -> str:
    """O texto que a editora mandou; sem ele, autor, ano, título e onde saiu."""
    if r.get("unstructured"):
        return " ".join(str(r["unstructured"]).split())[:1000]
    partes = [r.get("author", ""), f"({r['year']})" if r.get("year") else "",
              r.get("article-title") or r.get("volume-title") or "",
              r.get("journal-title") or r.get("series-title") or ""]
    return ". ".join(str(p).strip().rstrip(".") for p in partes if str(p).strip())[:1000]


def referencias_do_json(m: dict) -> list[ReferenciaCitada] | None:
    """A lista `reference` do Crossref, na ordem do artigo. Sem a lista, None."""
    if "reference" not in m:
        return None
    refs = []
    for r in (m.get("reference") or [])[:MAX_REFERENCIAS]:
        if not isinstance(r, dict):
            continue
        doi = normalizar_doi(str(r.get("DOI", ""))) or ""
        texto = _texto_da_referencia(r)
        if doi or texto:
            refs.append(ReferenciaCitada(doi=doi[:200], texto=texto))
    return refs


# Ponto único de troca: os testes substituem esta função para não acessar a rede.
buscar_metadados: BuscaMetadados = buscar_no_crossref
