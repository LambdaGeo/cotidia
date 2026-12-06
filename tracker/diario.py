"""Diário de um item: as anotações das sessões, separadas em trechos, ideias e dúvidas.

As anotações são texto livre em Markdown. Os atalhos do 📝 (ADR 0030) escrevem linhas
com marcas reconhecíveis, e é por elas que o diário separa:
  > …        destaque (trecho marcado, citação); linhas seguidas de ">" formam um trecho só
  💡 …       ideia
  ❓ …       dúvida
  📌 …       resumo: o que a sessão tratou, para lembrar depois se ainda sabe (ADR 0068)
  o resto    texto livre (fica com a sessão)
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import Registro, Sessao

TIPOS = {"resumos": "resumo", "trechos": "trecho", "ideias": "ideia", "duvidas": "duvida"}
ROTULOS = {"resumo": "Resumos", "trecho": "Destaques", "ideia": "Ideias", "duvida": "Dúvidas"}
MARCAS = {"💡": "ideia", "❓": "duvida", "📌": "resumo"}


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
        elif limpa[:1] in MARCAS:
            fechar_citacao()
            fechar_texto()
            saida.append(Bloco(MARCAS[limpa[:1]], limpa[1:].strip()))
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


def do_usuario(usuario, desde=None, registro_id: int | None = None) -> list[Entrada]:
    """Todas as sessões anotadas do usuário (o Diário do Caderno, ADR 0061), da mais
    recente para a mais antiga: aqui se lê o que foi pensado por último."""
    qs = (Sessao.objects.filter(usuario=usuario).exclude(nota="")
          .select_related("registro__item").order_by("-data", "-id"))
    if desde is not None:
        qs = qs.filter(data__gte=desde)
    if registro_id:
        qs = qs.filter(registro_id=registro_id)
    return [Entrada(s, blocos(s.nota)) for s in qs]


def ultima_anotacao(usuario, desde) -> Sessao | None:
    """A sessão anotada mais recente a partir de `desde` (para o Início)."""
    return (Sessao.objects.filter(usuario=usuario, data__gte=desde).exclude(nota="")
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
