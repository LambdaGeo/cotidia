"""Hook do MkDocs: põe no site os arquivos da raiz e conserta os links.

README, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY e CHANGELOG ficam na raiz do repositório, onde
o GitHub os procura. Este hook os acrescenta ao site como páginas, sem cópia no repositório.

Os links de qualquer página são reescritos pelo caminho no repositório: um arquivo da raiz que
virou página passa a apontar para a página; um arquivo dentro de docs/ fica como está; qualquer
outro arquivo do repositório (LICENSE, código, scripts) vira um link para o GitHub.
"""

from __future__ import annotations

import posixpath
import re
from pathlib import Path

from mkdocs.structure.files import File

REPOSITORIO = "https://github.com/profsergiocosta/cotidia"
RAIZ = Path(__file__).resolve().parent.parent

# arquivo na raiz -> página no site
PAGINAS = {
    "README.md": "instalacao.md",
    "CONTRIBUTING.md": "contribuir.md",
    "CODE_OF_CONDUCT.md": "codigo-de-conduta.md",
    "SECURITY.md": "seguranca.md",
    "CHANGELOG.md": "changelog.md",
}
ORIGEM = {pagina: arquivo for arquivo, pagina in PAGINAS.items()}

LINK = re.compile(r"(\]\()([^)\s]+)(\))")
SRC = re.compile(r'(\ssrc=")([^"]+)(")')  # imagens em HTML, como as telas do README


def on_files(files, config):
    for arquivo, pagina in PAGINAS.items():
        texto = (RAIZ / arquivo).read_text(encoding="utf-8")
        files.append(File.generated(config, pagina, content=texto))
    return files


def _caminho_no_repositorio(src_uri: str) -> str:
    return ORIGEM.get(src_uri, f"docs/{src_uri}")


def _reescrever(alvo: str, src_uri: str) -> str:
    if re.match(r"^[a-z][a-z0-9+.-]*:", alvo) or alvo.startswith(("#", "/")):
        return alvo
    caminho, _, ancora = alvo.partition("#")
    if not caminho:
        return alvo
    ancora = f"#{ancora}" if ancora else ""
    pasta_pagina = posixpath.dirname(src_uri)
    base = posixpath.dirname(_caminho_no_repositorio(src_uri))
    destino = posixpath.normpath(posixpath.join(base, caminho))
    if destino in PAGINAS:
        return posixpath.relpath(PAGINAS[destino], pasta_pagina or ".") + ancora
    if destino.startswith("docs/"):
        return posixpath.relpath(destino[len("docs/") :], pasta_pagina or ".") + ancora
    tipo = "tree" if (RAIZ / destino).is_dir() else "blob"
    return f"{REPOSITORIO}/{tipo}/main/{destino}{ancora}"


def on_page_markdown(markdown, page, config, files):
    src_uri = page.file.src_uri

    def trocar(m):
        return m.group(1) + _reescrever(m.group(2), src_uri) + m.group(3)

    def trocar_src(m):
        # O MkDocs não corrige caminhos dentro de HTML: o endereço é relativo à URL da página
        # (instalacao/), não ao arquivo .md.
        alvo = _reescrever(m.group(2), src_uri)
        if not re.match(r"^[a-z][a-z0-9+.-]*:", alvo):
            no_site = posixpath.normpath(posixpath.join(posixpath.dirname(src_uri), alvo))
            pasta_url = page.url if page.url.endswith("/") else posixpath.dirname(page.url)
            alvo = posixpath.relpath(no_site, pasta_url.rstrip("/") or ".")
        return m.group(1) + alvo + m.group(3)

    return SRC.sub(trocar_src, LINK.sub(trocar, markdown))
