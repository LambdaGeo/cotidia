"""Título (e canal) de vídeos e podcasts pelo oEmbed público, sem chave de API.

- YouTube: título e canal; o item vira Vídeo.
- Spotify: programa (/show/) ou episódio (/episode/); o item vira Podcast. Para programa, o
  título vem da própria página (og:title), porque o oEmbed devolve o último episódio.
  O Spotify não informa o autor.

O tipo também é reconhecido só pelo endereço (tipo_por_url), mesmo sem rede ou quando a
pessoa já digitou o título.
"""

import html
import re
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx


@dataclass
class Video:
    """Mídia achada pelo link (o nome ficou de quando só havia YouTube)."""

    titulo: str
    canal: str
    tipo: str = "video"


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def eh_youtube(url: str) -> bool:
    host = _host(url)
    return host in ("youtu.be", "youtube.com") or host.endswith(".youtube.com")


def eh_podcast_spotify(url: str) -> bool:
    """Programa ou episódio do Spotify (música e playlists não contam)."""
    if _host(url) != "open.spotify.com":
        return False
    partes = [p for p in urlparse(url).path.split("/") if p]
    if partes and partes[0].startswith("intl-"):  # /intl-pt/show/…
        partes = partes[1:]
    return bool(partes) and partes[0] in ("show", "episode")


def tipo_por_url(url: str) -> str | None:
    """Tipo pelo endereço, sem acessar a rede."""
    if eh_youtube(url):
        return "video"
    host = _host(url)
    if eh_podcast_spotify(url) or host == "podcasts.apple.com" \
            or host == "podcasts.google.com":
        return "podcast"
    return None


def _oembed(endpoint: str, url: str) -> dict | None:
    try:
        r = httpx.get(endpoint, params={"url": url, "format": "json"}, timeout=5.0,
                      follow_redirects=True)
        r.raise_for_status()
        return r.json()
    except (httpx.HTTPError, ValueError):
        return None


def _secao_spotify(url: str) -> str:
    partes = [p for p in urlparse(url).path.split("/") if p]
    if partes and partes[0].startswith("intl-"):
        partes = partes[1:]
    return partes[0] if partes else ""


_OG_TITLE = re.compile(
    r"""<meta[^>]+property=["']og:title["'][^>]+content=["']([^"']+)["']"""
    r"""|<meta[^>]+content=["']([^"']+)["'][^>]+property=["']og:title["']""", re.I)


def titulo_og(pagina: str) -> str:
    """O og:title de uma página HTML (o nome que aparece na pré-visualização do link)."""
    m = _OG_TITLE.search(pagina)
    return html.unescape((m.group(1) or m.group(2)).strip()) if m else ""


def _titulo_da_pagina(url: str) -> str:
    try:
        r = httpx.get(url, timeout=5.0, follow_redirects=True,
                      headers={"User-Agent": "Mozilla/5.0 (Cotidia)",
                               "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"})
        r.raise_for_status()
    except httpx.HTTPError:
        return ""
    return titulo_og(r.text[:200_000])


def buscar_midia(url: str) -> Video | None:
    """Nunca levanta exceção: sem resposta, o item é salvo com o que foi informado."""
    if eh_youtube(url):
        dados, tipo = _oembed("https://www.youtube.com/oembed", url), "video"
    elif eh_podcast_spotify(url):
        dados, tipo = _oembed("https://open.spotify.com/oembed", url), "podcast"
    else:
        return None
    titulo = ""
    if tipo == "podcast" and _secao_spotify(url) == "show":
        titulo = _titulo_da_pagina(url)  # nome do programa, não do último episódio
    if not dados and not titulo:
        return None
    dados = dados or {}
    titulo = titulo or (dados.get("title") or "").strip()
    canal = (dados.get("author_name") or "").strip()
    return Video(titulo, canal, tipo) if titulo else None


# Ponto único de troca: os testes substituem esta função para não acessar a rede.
buscar_video = buscar_midia
