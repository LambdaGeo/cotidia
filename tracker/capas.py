"""Capas (ADR 0044): a capa gerada continua o padrão; por cima dela pode haver a capa
oficial do catálogo (Open Library, pelo ISBN) e a capa que a pessoa escolheu (foto ou
galeria). Toda imagem é cortada em 2:3 e guardada pequena (WebP 300×450, ~30 KB)."""

import hashlib
import io

import httpx
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Item
from .servicos import Invalido, meu_registro

LARGURA, ALTURA = 300, 450
MAX_BYTES = 10 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 40_000_000  # foto de celular cabe; bomba de descompressão não


def processar(dados: bytes) -> bytes:
    """Qualquer imagem → WebP 300×450, cortada no centro e girada conforme o EXIF."""
    if len(dados) > MAX_BYTES:
        raise Invalido("imagem grande demais (máximo 10 MB)")
    try:
        img = Image.open(io.BytesIO(dados))
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise Invalido("o arquivo não é uma imagem") from e
    img = ImageOps.exif_transpose(img).convert("RGB")
    img = ImageOps.fit(img, (LARGURA, ALTURA), Image.LANCZOS, centering=(0.5, 0.45))
    saida = io.BytesIO()
    img.save(saida, "WEBP", quality=80, method=4)
    return saida.getvalue()


def _nome(prefixo: str, dados: bytes) -> str:
    return f"{prefixo}-{hashlib.sha256(dados).hexdigest()[:12]}.webp"


def _trocar(campo, nome: str, dados: bytes) -> None:
    antigo = campo.name
    campo.save(nome, ContentFile(dados), save=True)
    if antigo and antigo != campo.name:
        campo.storage.delete(antigo)


def definir_capa_propria(usuario, registro_id: int, dados: bytes):
    """A capa que a pessoa escolheu para o próprio registro."""
    r = meu_registro(usuario, registro_id)
    webp = processar(dados)
    _trocar(r.capa, _nome(f"r{r.id}", webp), webp)
    return r


def remover_capa_propria(usuario, registro_id: int):
    r = meu_registro(usuario, registro_id)
    if r.capa:
        nome = r.capa.name
        r.capa = ""
        r.save(update_fields=["capa"])
        r.capa.storage.delete(nome)
    return r


def baixar_openlibrary(isbn: str) -> bytes | None:
    """Capa grande da Open Library; None se não houver (default=false dá 404)."""
    try:
        resp = httpx.get(f"https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg",
                         params={"default": "false"}, timeout=8.0, follow_redirects=True,
                         headers={"User-Agent": "Cotidia (UFMA)"})
    except httpx.HTTPError:
        return None
    if resp.status_code != 200 or len(resp.content) < 1000:  # 1×1 de "sem capa"
        return None
    return resp.content


def buscar_capa_oficial(item: Item) -> bool:
    """Põe a capa oficial no item do catálogo, se houver ISBN e ainda não tiver capa.
    Nunca levanta exceção: sem capa, fica a gerada."""
    if not item.isbn or item.capa:
        return bool(item.capa)
    dados = baixar_openlibrary(item.isbn)
    if not dados:
        return False
    try:
        webp = processar(dados)
    except Invalido:
        return False
    _trocar(item.capa, _nome(f"i{item.id}", webp), webp)
    return True
