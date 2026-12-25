"""Diário de um item: as anotações das sessões, separadas em trechos, ideias e dúvidas.

As anotações são texto livre em Markdown. Os atalhos do ✎ (ADR 0030) escrevem linhas
com marcas reconhecíveis, e é por elas que o diário separa (palavras, ADR 0069):
  Resumo: …  o que a sessão tratou, para lembrar depois se ainda sabe (ADR 0068)
  > …        destaque (trecho marcado, citação); linhas seguidas de ">" formam um trecho só
  Ideia: …   ideia
  Dúvida: …  dúvida
  o resto    texto livre (fica com a sessão)
Valem também em inglês (Summary:, Idea:, Question:) e os emojis antigos (📌 💡 ❓).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .models import Registro, Sessao

TIPOS = {"resumos": "resumo", "trechos": "trecho", "ideias": "ideia", "duvidas": "duvida"}
ROTULOS = {"resumo": "Resumos", "trecho": "Destaques", "ideia": "Ideias", "duvida": "Dúvidas"}
MARCAS = {"💡": "ideia", "❓": "duvida", "📌": "resumo"}  # antigas (antes da ADR 0069)
PALAVRAS = {"resumo": "resumo", "summary": "resumo", "ideia": "ideia", "idea": "ideia",
            "dúvida": "duvida", "duvida": "duvida", "question": "duvida"}
_PALAVRA = re.compile(r"^(" + "|".join(PALAVRAS) + r")\s*:\s*", re.IGNORECASE)


def marca(linha: str) -> tuple[str, str] | None:
    """(tipo, texto) se a linha começa com uma marca de resumo, ideia ou dúvida."""
    limpa = linha.strip()
    if limpa[:1] in MARCAS:
        return MARCAS[limpa[:1]], limpa[1:].strip()
    m = _PALAVRA.match(limpa)
    if m:
        return PALAVRAS[m.group(1).lower()], limpa[m.end():].strip()
    return None


@dataclass
class Bloco:
    tipo: str  # resumo, trecho, ideia, duvida, texto
    texto: str


@dataclass
class Entrada:
    sessao: Sessao
    blocos: list[Bloco] = field(default_factory=list)


def blocos(nota: str) -> list[Bloco]:
    saida: list[Bloco] = []
    citacao: list[str] = []
    texto: list[str] = []

    def fechar_citacao():
        if citacao:
            saida.append(Bloco("trecho", "\n".join(citacao).strip()))
            citacao.clear()

    def fechar_texto():
        if "".join(texto).strip():
            saida.append(Bloco("texto", "\n".join(texto).strip()))
        texto.clear()

    for linha in nota.splitlines():
        limpa = linha.strip()
        if limpa.startswith(">"):
            fechar_texto()
            citacao.append(limpa[1:].lstrip())
        elif m := marca(limpa):
            fechar_citacao()
            fechar_texto()
            saida.append(Bloco(*m))
        else:
            fechar_citacao()
            texto.append(linha)
    fechar_citacao()
    fechar_texto()
    return saida


def do_registro(registro: Registro) -> list[Entrada]:
    """Sessões com anotação, da mais antiga para a mais recente (a leitura acontecendo)."""
    return [Entrada(s, blocos(s.nota))
            for s in registro.sessoes.exclude(nota="").order_by("data", "id")]


# A nota que a revisão de cartões escreve sozinha (ADR 0131) não é anotação: fica fora do
# Diário do Caderno e do Início; na página da "Revisão de cartões" ela aparece.
_NOTA_AUTOMATICA = "Cartões revisados hoje:"


def do_usuario(usuario, desde=None, registro_id: int | None = None) -> list[Entrada]:
    """Todas as sessões anotadas do usuário (o Diário do Caderno, ADR 0061), da mais
    recente para a mais antiga: aqui se lê o que foi pensado por último."""
    qs = (Sessao.objects.filter(usuario=usuario).exclude(nota="")
          .exclude(nota__startswith=_NOTA_AUTOMATICA)
          .select_related("registro__item").order_by("-data", "-id"))
    if desde is not None:
        qs = qs.filter(data__gte=desde)
    if registro_id:
        qs = qs.filter(registro_id=registro_id)
    return [Entrada(s, blocos(s.nota)) for s in qs]


def ultima_anotacao(usuario, desde) -> Sessao | None:
    """A sessão anotada mais recente a partir de `desde` (para o Início)."""
    return (Sessao.objects.filter(usuario=usuario, data__gte=desde).exclude(nota="")
            .exclude(nota__startswith=_NOTA_AUTOMATICA)
            .select_related("registro__item").order_by("-data", "-id").first())


def markdown_geral(usuario, entradas: list[Entrada]) -> str:
    """O Diário do Caderno num .md, por dia, com o item de cada anotação."""
    linhas = ["# Diário", ""]
    dia = None
    for e in entradas:
        s = e.sessao
        if s.data != dia:
            dia = s.data
            linhas += [f"## {s.data:%d/%m/%Y}", ""]
        linhas += [f"### {s.registro.item.titulo} · {s.minutos} min", "", s.nota.strip(), ""]
    return "\n".join(linhas)


def resumo_da_nota(nota: str) -> str:
    """Os resumos (📌) de uma sessão, juntos numa linha; vazio se não houver (ADR 0068)."""
    return " · ".join(b.texto for b in blocos(nota or "") if b.tipo == "resumo")


def contagem(entradas: list[Entrada]) -> dict[str, int]:
    n = {"resumo": 0, "trecho": 0, "ideia": 0, "duvida": 0}
    for e in entradas:
        for b in e.blocos:
            if b.tipo in n:
                n[b.tipo] += 1
    return n


def markdown(registro: Registro, entradas: list[Entrada]) -> str:
    """O diário inteiro num arquivo .md (para o Obsidian, uma resenha, um fichamento)."""
    linhas = [f"# Diário: {registro.item.titulo}", ""]
    autores = ", ".join(str(a.autor) for a in registro.item.autorias.all())
    if autores:
        linhas += [autores, ""]
    for e in entradas:
        s = e.sessao
        cab = f"## {s.data:%d/%m/%Y} · {s.minutos} min"
        if s.posicao is not None:
            cab += f" · até {s.posicao} {registro.unidade}"
        linhas += [cab, "", s.nota.strip(), ""]
    return "\n".join(linhas)
