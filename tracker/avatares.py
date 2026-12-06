# ruff: noqa: E501  (desenhos SVG em linhas longas)
"""Avatares do perfil: bichinhos desenhados pelo próprio app, sem imagens enviadas (ADR 0070).

O social do Cotidia serve para motivar, não para expor: ninguém sobe foto. Cada pessoa escolhe
um bicho e uma cor de fundo; sem escolha, aparece a inicial do nome, como antes.
Os desenhos usam viewBox 0 0 64 64; o fundo é um círculo na cor escolhida.
"""

from __future__ import annotations

from django.utils.html import format_html
from django.utils.safestring import SafeString

_OLHO = "#1d232b"
_ROSA = "#f28b9b"
_BORDA = 'stroke="#0000001f" stroke-width="1"'


def _olhos(y=33, dx=6.5, r=2.3) -> str:
    return (f'<circle cx="{32 - dx}" cy="{y}" r="{r}" fill="{_OLHO}"/>'
            f'<circle cx="{32 + dx}" cy="{y}" r="{r}" fill="{_OLHO}"/>')


def _sorriso(y=41, w=4) -> str:
    return (f'<path d="M{32 - w} {y}q{w} {w * .8} {w * 2} 0" fill="none" stroke="{_OLHO}" '
            'stroke-width="1.8" stroke-linecap="round"/>')


# slug: (nome, desenho)
BICHOS: dict[str, tuple[str, str]] = {
    "gato": ("Gato",
             f'<path d="M15 26 19 8l12 12zM49 26 45 8 33 20z" fill="#f4a261" {_BORDA}/>'
             f'<circle cx="32" cy="36" r="18" fill="#f4a261" {_BORDA}/>' + _olhos(34)
             + f'<path d="M30 39.5h4l-2 2.5z" fill="{_ROSA}"/>' + _sorriso(43, 3)),
    "urso": ("Urso",
             f'<circle cx="16" cy="20" r="7" fill="#a0703f" {_BORDA}/>'
             f'<circle cx="48" cy="20" r="7" fill="#a0703f" {_BORDA}/>'
             '<circle cx="16" cy="20" r="3.5" fill="#e0b48a"/><circle cx="48" cy="20" r="3.5" fill="#e0b48a"/>'
             f'<circle cx="32" cy="36" r="19" fill="#a0703f" {_BORDA}/>'
             '<ellipse cx="32" cy="43" rx="9" ry="7" fill="#e0b48a"/>' + _olhos(31)
             + f'<ellipse cx="32" cy="40" rx="3.2" ry="2.2" fill="{_OLHO}"/>' + _sorriso(44.5, 2.5)),
    "coelho": ("Coelho",
               f'<ellipse cx="24" cy="15" rx="5.5" ry="13" fill="#f6f1ec" {_BORDA}/>'
               f'<ellipse cx="40" cy="15" rx="5.5" ry="13" fill="#f6f1ec" {_BORDA}/>'
               f'<ellipse cx="24" cy="15" rx="2.5" ry="9" fill="{_ROSA}"/>'
               f'<ellipse cx="40" cy="15" rx="2.5" ry="9" fill="{_ROSA}"/>'
               f'<circle cx="32" cy="40" r="17" fill="#f6f1ec" {_BORDA}/>' + _olhos(38, 6)
               + f'<ellipse cx="32" cy="44" rx="2.4" ry="1.7" fill="{_ROSA}"/>' + _sorriso(47, 2.5)),
    "raposa": ("Raposa",
               f'<path d="M14 28 17 7l14 13zM50 28 47 7 33 20z" fill="#e76f51" {_BORDA}/>'
               f'<circle cx="32" cy="36" r="18" fill="#e76f51" {_BORDA}/>'
               '<path d="M16 38q16 22 32 0q-8 4-16 4t-16-4z" fill="#fff8f0"/>' + _olhos(33)
               + f'<ellipse cx="32" cy="42" rx="2.8" ry="2" fill="{_OLHO}"/>'),
    "coruja": ("Coruja",
               f'<path d="M14 22 16 8l9 8zM50 22 48 8l-9 8z" fill="#8d6e63" {_BORDA}/>'
               f'<circle cx="32" cy="35" r="20" fill="#8d6e63" {_BORDA}/>'
               '<circle cx="24.5" cy="32" r="7.5" fill="#fff"/><circle cx="39.5" cy="32" r="7.5" fill="#fff"/>'
               f'<circle cx="24.5" cy="32" r="3.4" fill="{_OLHO}"/><circle cx="39.5" cy="32" r="3.4" fill="{_OLHO}"/>'
               '<path d="M29 39h6l-3 5z" fill="#f4a261"/>'),
    "panda": ("Panda",
              f'<circle cx="16" cy="20" r="7" fill="{_OLHO}"/><circle cx="48" cy="20" r="7" fill="{_OLHO}"/>'
              f'<circle cx="32" cy="36" r="19" fill="#fbfbfb" {_BORDA}/>'
              f'<ellipse cx="24.5" cy="33" rx="4.5" ry="5.5" fill="{_OLHO}" transform="rotate(-25 24.5 33)"/>'
              f'<ellipse cx="39.5" cy="33" rx="4.5" ry="5.5" fill="{_OLHO}" transform="rotate(25 39.5 33)"/>'
              '<circle cx="25" cy="33" r="1.5" fill="#fff"/><circle cx="39" cy="33" r="1.5" fill="#fff"/>'
              f'<ellipse cx="32" cy="41" rx="2.8" ry="2" fill="{_OLHO}"/>' + _sorriso(44.5, 2.5)),
    "sapo": ("Sapo",
             f'<circle cx="21" cy="22" r="8" fill="#7cb342" {_BORDA}/>'
             f'<circle cx="43" cy="22" r="8" fill="#7cb342" {_BORDA}/>'
             f'<ellipse cx="32" cy="39" rx="21" ry="15" fill="#7cb342" {_BORDA}/>'
             '<circle cx="21" cy="22" r="4.5" fill="#fff"/><circle cx="43" cy="22" r="4.5" fill="#fff"/>'
             f'<circle cx="21" cy="22.5" r="2.2" fill="{_OLHO}"/><circle cx="43" cy="22.5" r="2.2" fill="{_OLHO}"/>'
             f'<path d="M22 41q10 8 20 0" fill="none" stroke="{_OLHO}" stroke-width="1.8" stroke-linecap="round"/>'),
    "pinguim": ("Pinguim",
                f'<circle cx="32" cy="34" r="20" fill="#263238" {_BORDA}/>'
                '<path d="M32 22c-6-5-15-1-15 10 0 10 7 17 15 17s15-7 15-17c0-11-9-15-15-10z" fill="#fbfbfb"/>'
                + _olhos(32, 6) + '<path d="M28.5 37h7l-3.5 4.5z" fill="#f4a261"/>'),
    "leao": ("Leão",
             '<circle cx="32" cy="34" r="23" fill="#c76b29"/>'
             f'<circle cx="32" cy="35" r="16" fill="#f6c177" {_BORDA}/>'
             '<circle cx="21" cy="22" r="4" fill="#f6c177"/><circle cx="43" cy="22" r="4" fill="#f6c177"/>'
             + _olhos(33, 6) + f'<path d="M29.5 38.5h5L32 41.5z" fill="{_OLHO}"/>' + _sorriso(43.5, 2.8)),
    "cachorro": ("Cachorro",
                 f'<circle cx="32" cy="36" r="17" fill="#d4a373" {_BORDA}/>'
                 '<ellipse cx="15.5" cy="34" rx="6" ry="12" fill="#8d5a3b" transform="rotate(12 15.5 34)"/>'
                 '<ellipse cx="48.5" cy="34" rx="6" ry="12" fill="#8d5a3b" transform="rotate(-12 48.5 34)"/>'
                 '<ellipse cx="32" cy="43" rx="8" ry="6" fill="#f3e3d1"/>' + _olhos(33, 6)
                 + f'<ellipse cx="32" cy="40" rx="3.2" ry="2.3" fill="{_OLHO}"/>' + _sorriso(44.5, 2.5)),
    "rato": ("Ratinho",
             f'<circle cx="16" cy="22" r="10" fill="#b0bec5" {_BORDA}/>'
             f'<circle cx="48" cy="22" r="10" fill="#b0bec5" {_BORDA}/>'
             f'<circle cx="16" cy="22" r="5.5" fill="{_ROSA}"/><circle cx="48" cy="22" r="5.5" fill="{_ROSA}"/>'
             f'<circle cx="32" cy="38" r="16" fill="#b0bec5" {_BORDA}/>' + _olhos(36, 6)
             + f'<circle cx="32" cy="42" r="2.3" fill="{_ROSA}"/>'
             '<path d="M20 41h-8M20 44l-7 2M44 41h8M44 44l7 2" stroke="#78909c" stroke-width="1.2" stroke-linecap="round"/>'),
    "pintinho": ("Pintinho",
                 '<path d="M30 17q-2-7 3-9-1 5 3 8" fill="#ffca28"/>'
                 f'<circle cx="32" cy="36" r="18" fill="#ffd54f" {_BORDA}/>' + _olhos(33, 6)
                 + '<path d="M28 38h8l-4 5z" fill="#f4a261"/>'
                 '<circle cx="20" cy="40" r="3" fill="#f8a5a5" opacity=".6"/><circle cx="44" cy="40" r="3" fill="#f8a5a5" opacity=".6"/>'),
}

# slug: (nome, cor de fundo)
CORES: dict[str, tuple[str, str]] = {
    "azul": ("Azul", "#cfe2fb"),
    "ciano": ("Ciano", "#c7f0f5"),
    "verde": ("Verde", "#d5f1dc"),
    "amarelo": ("Amarelo", "#fbefc4"),
    "laranja": ("Laranja", "#fde0c9"),
    "rosa": ("Rosa", "#fbd8e8"),
    "lilas": ("Lilás", "#e3dcfb"),
    "cinza": ("Cinza", "#e3e6ea"),
}
COR_PADRAO = "azul"


def svg(bicho: str, cor: str = "") -> SafeString:
    """O avatar como <svg> (sem tamanho: quem usa define pelo CSS). Os desenhos e as cores são
    constantes deste módulo; nada vem da pessoa, além da escolha entre eles."""
    _, desenho = BICHOS[bicho]
    fundo = CORES.get(cor or COR_PADRAO, CORES[COR_PADRAO])[1]
    return format_html('<svg class="avatar-svg" viewBox="0 0 64 64" aria-hidden="true">'
                       '<circle class="fundo" cx="32" cy="32" r="32" fill="{}"/>{}</svg>',
                       fundo, SafeString(desenho))  # nosec B703: desenho é constante deste módulo
