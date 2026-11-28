"""Título e canal de vídeos do YouTube pelo oEmbed público (sem chave de API)."""

from dataclasses import dataclass
from urllib.parse import urlparse

import httpx


@dataclass
class Video:
    titulo: str
    canal: str


def eh_youtube(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in ("youtu.be", "youtube.com") or host.endswith(".youtube.com")


def buscar_youtube(url: str) -> Video | None:
    """Nunca levanta exceção: sem resposta, o item é salvo com o que foi informado."""
    if not eh_youtube(url):
        return None
    try:
        r = httpx.get("https://www.youtube.com/oembed",
                      params={"url": url, "format": "json"}, timeout=5.0)
        r.raise_for_status()
        dados = r.json()
    except (httpx.HTTPError, ValueError):
        return None
    titulo = (dados.get("title") or "").strip()
    return Video(titulo, (dados.get("author_name") or "").strip()) if titulo else None


# Ponto único de troca: os testes substituem esta função para não acessar a rede.
buscar_video = buscar_youtube
