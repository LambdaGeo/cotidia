"""Capas (ADR 0044): a capa gerada continua o padrão; por cima dela pode haver a capa
oficial do catálogo (Open Library, pelo ISBN) e a capa que a pessoa escolheu (foto ou
galeria, ou link da internet). Toda imagem é cortada em 2:3 e guardada pequena
(WebP 300×450, ~30 KB)."""

import hashlib
import io
import ipaddress
import re
import socket
from collections import Counter
from urllib.parse import urljoin, urlparse

import httpx
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Item
from .servicos import Invalido, meu_registro

LARGURA, ALTURA = 300, 450
MAX_BYTES = 10 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 40_000_000  # foto de celular cabe; bomba de descompressão não


def _cor_da_borda(img: Image.Image) -> tuple[int, int, int]:
    """A cor mais comum na borda da imagem (o "fundo" de um logo)."""
    w, h = img.size
    pequena = img.resize((max(1, min(w, 64)), max(1, min(h, 64))))
    pw, ph = pequena.size
    px = pequena.load()
    borda = [px[x, y] for x in range(pw) for y in (0, ph - 1)] + \
            [px[x, y] for y in range(ph) for x in (0, pw - 1)]
    # arredonda para juntar tons quase iguais (compressão, antisserrilhado)
    def balde(cor):
        return tuple(c // 8 for c in cor[:3])
    vencedor = Counter(balde(cor) for cor in borda).most_common(1)[0][0]
    iguais = [cor[:3] for cor in borda if balde(cor) == vencedor]
    return tuple(round(sum(c[i] for c in iguais) / len(iguais)) for i in range(3))


def processar(dados: bytes) -> bytes:
    """Qualquer imagem → WebP 300×450, girada conforme o EXIF.

    Foto de capa (já em pé, perto de 2:3) é cortada no centro. Imagem quadrada ou deitada
    (logo de app, print) não é cortada: vai inteira, centralizada, sobre a cor da sua
    própria borda (ADR 0044, adendo). Transparência vira essa cor de fundo."""
    if len(dados) > MAX_BYTES:
        raise Invalido("imagem grande demais (máximo 10 MB)")
    try:
        img = Image.open(io.BytesIO(dados))
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise Invalido("o arquivo não é uma imagem") from e
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        opaca = img.getchannel("A").point(lambda a: 255 if a > 200 else 0)
        fundo_rgb = (_cor_da_borda(Image.composite(img, Image.new("RGBA", img.size, (255,) * 4),
                                                   opaca).convert("RGB"))
                     if opaca.getbbox() else (255, 255, 255))
        base = Image.new("RGBA", img.size, fundo_rgb + (255,))
        img = Image.alpha_composite(base, img).convert("RGB")
    else:
        img = img.convert("RGB")
    proporcao = img.width / img.height
    if 0.55 <= proporcao <= 0.8:
        img = ImageOps.fit(img, (LARGURA, ALTURA), Image.LANCZOS, centering=(0.5, 0.45))
    else:
        fundo = Image.new("RGB", (LARGURA, ALTURA), _cor_da_borda(img))
        caixa = (int(LARGURA * 0.86), int(ALTURA * 0.86))
        img = ImageOps.contain(img, caixa, Image.LANCZOS)
        fundo.paste(img, ((LARGURA - img.width) // 2, int((ALTURA - img.height) * 0.45)))
        img = fundo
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


# --- Capa por link da internet --------------------------------------------------------
# O servidor baixa a imagem; por isso só endereços públicos (nada de localhost, rede
# interna da VM ou metadados de nuvem), no máximo 3 redirecionamentos, cada um conferido.


MAX_REDIRECIONAMENTOS = 3


def endereco_publico(host: str) -> bool:
    """True só se todos os IPs do host forem públicos."""
    if not host:
        return False
    try:
        infos = socket.getaddrinfo(host, None)
    except (socket.gaierror, UnicodeError):
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global or ip.is_multicast:
            return False
    return bool(infos)


def _requisitar(url: str) -> tuple[int, dict, bytes]:
    """GET sem seguir redirecionamentos, lendo no máximo MAX_BYTES + 1."""
    with httpx.Client(timeout=8.0, follow_redirects=False,
                      headers={"User-Agent": "Mozilla/5.0 (Cotidia)"}) as cliente:
        with cliente.stream("GET", url) as resp:
            corpo = b""
            for parte in resp.iter_bytes():
                corpo += parte
                if len(corpo) > MAX_BYTES:
                    break
            return resp.status_code, dict(resp.headers), corpo


def _og_image(pagina: str) -> str:
    m = re.search(r"""<meta[^>]+property=["']og:image(?::url)?["'][^>]+content=["']([^"']+)["']"""
                  r"""|<meta[^>]+content=["']([^"']+)["'][^>]+property=["']og:image["']""",
                  pagina, re.I)
    return (m.group(1) or m.group(2)).strip() if m else ""


def baixar_imagem(url: str, _pagina_ja_lida: bool = False) -> bytes:
    """Baixa a imagem do link (ou a og:image, se o link for de uma página)."""
    for _ in range(MAX_REDIRECIONAMENTOS + 1):
        partes = urlparse(url)
        if partes.scheme not in ("http", "https"):
            raise Invalido("use um link http(s)")
        if not endereco_publico(partes.hostname or ""):
            raise Invalido("esse endereço não é permitido")
        try:
            status, cabecalhos, corpo = _requisitar(url)
        except httpx.HTTPError as e:
            raise Invalido("não foi possível baixar o link") from e
        if status in (301, 302, 303, 307, 308) and cabecalhos.get("location"):
            url = urljoin(url, cabecalhos["location"])
            continue
        if status != 200:
            raise Invalido(f"o link respondeu {status}")
        tipo = cabecalhos.get("content-type", "").lower()
        if tipo.startswith("image/"):
            return corpo
        if "html" in tipo and not _pagina_ja_lida:
            imagem = _og_image(corpo[:300_000].decode("utf-8", "replace"))
            if imagem:
                return baixar_imagem(urljoin(url, imagem), _pagina_ja_lida=True)
            raise Invalido("a página não indica uma imagem; copie o link da própria imagem")
        raise Invalido("o link não é de uma imagem")
    raise Invalido("redirecionamentos demais")


def capa_por_link(usuario, registro_id: int, url: str):
    return definir_capa_propria(usuario, registro_id, baixar_imagem(url.strip()))
