"""Capas (ADR 0044, 0100): a capa gerada continua o padrão; por cima dela pode haver a capa
oficial do catálogo (Open Library, pelo ISBN). A foto pessoal saiu (ADR 0100). Toda imagem é
cortada em 2:3 e guardada pequena (WebP 300×450, ~30 KB), e dela sai a cor da lombada."""

import hashlib
import io
from collections import Counter

import httpx
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Item
from .servicos import Invalido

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


# A lombada precisa se destacar do fundo claro da página: contraste de pelo menos 3:1 com o
# branco, o mínimo da WCAG para componentes de interface (1.4.11). Uma capa clara demais
# (branca, amarela, ciano vivo) tem a cor escurecida até chegar lá, sem mudar o matiz.
CONTRASTE_MINIMO = 3.0


def _luminancia(rgb) -> float:
    def canal(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste_com_branco(rgb) -> float:
    return 1.05 / (_luminancia(rgb) + 0.05)


def cor_da_lombada(dados: bytes) -> str:
    """A cor que mais ocupa a capa (#rrggbb), escurecida se for clara demais para lombada."""
    try:
        img = Image.open(io.BytesIO(dados)).convert("RGB")
    except (UnidentifiedImageError, OSError):
        return ""
    paleta = img.resize((60, 90)).quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    contagem = sorted(paleta.getcolors() or [], reverse=True)
    if not contagem:
        return ""
    cores = paleta.getpalette()
    indice = contagem[0][1]
    rgb = tuple(cores[indice * 3:indice * 3 + 3])
    while contraste_com_branco(rgb) < CONTRASTE_MINIMO:
        rgb = tuple(int(c * 0.9) for c in rgb)
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def _nome(prefixo: str, dados: bytes) -> str:
    return f"{prefixo}-{hashlib.sha256(dados).hexdigest()[:12]}.webp"


def _trocar(campo, nome: str, dados: bytes) -> None:
    antigo = campo.name
    campo.save(nome, ContentFile(dados), save=True)
    if antigo and antigo != campo.name:
        campo.storage.delete(antigo)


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
    item.cor_capa = cor_da_lombada(webp)
    item.save(update_fields=["cor_capa"])
    return True
