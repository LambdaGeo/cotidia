"""Metadados de livros pelo ISBN (ADR 0025): Open Library e, para o que faltar, Google
Books. Ambas são abertas e sem chave. Muitos livros não têm DOI; o ISBN cobre esses."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import httpx

from .normalizacao import separar_nome


def _digitos(texto: str) -> str:
    t = texto.strip()
    t = re.sub(r"^(isbn(-1[03])?:?)\s*", "", t, flags=re.IGNORECASE)
    if not re.fullmatch(r"[0-9Xx\s-]{10,17}", t):
        return ""
    return re.sub(r"[\s-]", "", t).upper()


def _valido_10(d: str) -> bool:
    if not re.fullmatch(r"\d{9}[\dX]", d):
        return False
    soma = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(d))
    return soma % 11 == 0


def _valido_13(d: str) -> bool:
    if not re.fullmatch(r"97[89]\d{10}", d):
        return False
    soma = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d))
    return soma % 10 == 0


def para_13(isbn10: str) -> str:
    base = "978" + isbn10[:9]
    verificador = (10 - sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(base))
                   % 10) % 10
    return base + str(verificador)


def normalizar_isbn(texto: str) -> str | None:
    """'978-85-7522-805-0', 'ISBN 8575228056' → ISBN-13 sem hífens; inválido → None.
    O dígito verificador evita confundir um número qualquer com um ISBN."""
    d = _digitos(texto)
    if len(d) == 13 and _valido_13(d):
        return d
    if len(d) == 10 and _valido_10(d):
        return para_13(d)
    return None


@dataclass
class Livro:
    titulo: str
    autores: list[tuple[str, str]] = field(default_factory=list)  # (nome, sobrenome)
    editora: str = ""
    ano: int | None = None
    paginas_total: int | None = None
    url: str = ""

    def completar(self, outro: Livro | None) -> Livro:
        """Preenche o que falta com os dados da outra fonte."""
        if outro:
            self.titulo = self.titulo or outro.titulo
            self.autores = self.autores or outro.autores
            self.editora = self.editora or outro.editora
            self.ano = self.ano or outro.ano
            self.paginas_total = self.paginas_total or outro.paginas_total
            self.url = self.url or outro.url
        return self


def _ano(texto) -> int | None:
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", str(texto or ""))
    return int(m.group(1)) if m else None


def _titulo(titulo: str, subtitulo: str) -> str:
    titulo, subtitulo = (titulo or "").strip(), (subtitulo or "").strip()
    return f"{titulo}: {subtitulo}" if titulo and subtitulo else titulo


def _paginas(valor) -> int | None:
    try:
        n = int(valor)
    except (TypeError, ValueError):
        return None
    return n if 0 < n < 100_000 else None


def buscar_open_library(isbn: str) -> Livro | None:
    try:
        r = httpx.get("https://openlibrary.org/api/books",
                      params={"bibkeys": f"ISBN:{isbn}", "format": "json", "jscmd": "data"},
                      timeout=6.0, headers={"User-Agent": "AcademicTracker (UFMA)"})
        r.raise_for_status()
        dados = r.json().get(f"ISBN:{isbn}") or {}
    except (httpx.HTTPError, ValueError, AttributeError):
        return None
    titulo = _titulo(dados.get("title", ""), dados.get("subtitle", ""))
    if not titulo:
        return None
    return Livro(
        titulo=titulo,
        autores=[separar_nome(a.get("name", "")) for a in dados.get("authors") or []
                 if isinstance(a, dict) and a.get("name")],
        editora=next((p.get("name", "") for p in dados.get("publishers") or []
                      if isinstance(p, dict)), ""),
        ano=_ano(dados.get("publish_date")),
        paginas_total=_paginas(dados.get("number_of_pages")),
        url=dados.get("url", "") if str(dados.get("url", "")).startswith("https://") else "",
    )


def buscar_google_books(isbn: str) -> Livro | None:
    try:
        r = httpx.get("https://www.googleapis.com/books/v1/volumes",
                      params={"q": f"isbn:{isbn}"}, timeout=6.0)
        r.raise_for_status()
        itens = r.json().get("items") or []
        info = itens[0].get("volumeInfo") or {} if itens else {}
    except (httpx.HTTPError, ValueError, AttributeError, IndexError):
        return None
    titulo = _titulo(info.get("title", ""), info.get("subtitle", ""))
    if not titulo:
        return None
    link = str(info.get("canonicalVolumeLink") or info.get("infoLink") or "")
    return Livro(
        titulo=titulo,
        autores=[separar_nome(a) for a in info.get("authors") or [] if isinstance(a, str)],
        editora=str(info.get("publisher") or ""),
        ano=_ano(info.get("publishedDate")),
        paginas_total=_paginas(info.get("pageCount")),
        url=link.replace("http://", "https://", 1),
    )


def buscar_livro(isbn: str) -> Livro | None:
    """Nunca levanta exceção. Open Library primeiro; Google Books completa o que faltar
    (costuma ter mais livros brasileiros e o número de páginas)."""
    livro = buscar_open_library(isbn)
    if livro is None or not (livro.autores and livro.paginas_total and livro.editora):
        outro = buscar_google_books(isbn)
        livro = livro.completar(outro) if livro else outro
    return livro


# Ponto único de troca: os testes substituem esta função para não acessar a rede.
buscar_isbn = buscar_livro
