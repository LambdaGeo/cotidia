"""Busca de metadados por DOI no Crossref."""

from dataclasses import dataclass
from typing import Protocol

import httpx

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
            headers={"User-Agent": "AcademicTracker/0.2 (https://github.com/lambdageo-edu)"},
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
    )


# Ponto único de troca: os testes substituem esta função para não acessar a rede.
buscar_metadados: BuscaMetadados = buscar_no_crossref
