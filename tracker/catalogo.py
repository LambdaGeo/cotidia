"""Autores e veículos: tabelas compartilhadas, sem variações de escrita (ADR 0021).

Todo cadastro passa por obter_ou_criar_*: se a chave normalizada já existe,
o registro existente é reaproveitado ("Youtube" vira o "YouTube" já cadastrado).
"""

import re
from urllib.parse import urlparse

from django.db import transaction
from django.db.models import Count, F, Q, QuerySet

from .models import (
    CATEGORIA_POR_TIPO,
    Autor,
    Autoria,
    CategoriaVeiculo,
    Item,
    Perfil,
    Veiculo,
    Visibilidade,
)
from .normalizacao import chave_autor, chave_texto, separar_nome

# --- Autores ----------------------------------------------------------------


def autores_de_texto(texto: str) -> list[str]:
    """Um autor por linha. Numa linha só, aceita ';' como separador.
    Vírgula não separa autores: ela separa 'Sobrenome, Nome'."""
    linhas = [x.strip() for x in texto.splitlines() if x.strip()]
    if len(linhas) == 1 and ";" in linhas[0]:
        linhas = [x.strip() for x in linhas[0].split(";") if x.strip()]
    return linhas


def obter_ou_criar_autor(usuario, nome_ou_par: str | tuple[str, str]) -> Autor:
    if isinstance(nome_ou_par, tuple):
        nome, sobrenome = (p.strip() for p in nome_ou_par)
    else:
        nome, sobrenome = separar_nome(nome_ou_par)
    if not sobrenome and nome:
        nome, sobrenome = "", nome
    existente = Autor.objects.filter(chave=chave_autor(nome, sobrenome)).first()
    if existente:
        return existente
    return Autor.objects.create(nome=nome[:200], sobrenome=sobrenome[:200], criado_por=usuario)


@transaction.atomic
def definir_autores(usuario, item: Item, autores: list[str | tuple[str, str]]) -> None:
    """Substitui a lista de autores do item, na ordem dada, sem repetir."""
    item.autorias.all().delete()
    vistos = set()
    for entrada in autores:
        if not (entrada if isinstance(entrada, str) else "".join(entrada)).strip():
            continue
        autor = obter_ou_criar_autor(usuario, entrada)
        if autor.id in vistos:
            continue
        vistos.add(autor.id)
        Autoria.objects.create(item=item, autor=autor, ordem=len(vistos) - 1)


def _filtro_por_palavras(texto: str, campo: str) -> Q:
    q = Q()
    for palavra in chave_texto(texto).split():
        q &= Q(**{f"{campo}__contains": palavra})
    return q


def sugerir_autores(texto: str, limite: int = 8) -> list[dict]:
    if len(chave_texto(texto)) < 2:
        return []
    qs = (Autor.objects.filter(_filtro_por_palavras(texto, "chave"))
          .annotate(usos=Count("autorias")).order_by("-usos", "sobrenome")[:limite])
    return [{"nome": a.nome_citacao, "rotulo": a.nome_completo, "usos": a.usos} for a in qs]


# --- Veículos ---------------------------------------------------------------


def obter_ou_criar_veiculo(usuario, nome: str, categoria: str) -> Veiculo | None:
    nome = re.sub(r"\s+", " ", nome or "").strip()
    if not nome:
        return None
    existente = Veiculo.objects.filter(chave=chave_texto(nome)).first()
    if existente:
        return existente  # mantém a categoria de quem cadastrou primeiro
    if categoria not in CategoriaVeiculo.values:
        categoria = CategoriaVeiculo.PLATAFORMA
    return Veiculo.objects.create(nome=nome[:300], categoria=categoria, criado_por=usuario)


def sugerir_veiculos(texto: str, categoria: str | None = None, limite: int = 8) -> list[dict]:
    if len(chave_texto(texto)) < 2:
        return []
    usos = Count("itens", distinct=True) + Count("itens_editados", distinct=True)
    qs = Veiculo.objects.filter(_filtro_por_palavras(texto, "chave")).annotate(usos=usos)
    # a categoria pedida aparece primeiro, mas as outras não somem
    lista = sorted(qs, key=lambda v: (v.categoria != categoria, -v.usos, v.nome))[:limite]
    return [{"nome": v.nome, "categoria": v.get_categoria_display(), "usos": v.usos}
            for v in lista]


# Plataformas reconhecidas pelo endereço do link.
_PLATAFORMAS = {
    "youtube.com": "YouTube", "youtu.be": "YouTube", "vimeo.com": "Vimeo",
    "coursera.org": "Coursera", "udemy.com": "Udemy", "edx.org": "edX",
    "khanacademy.org": "Khan Academy", "alura.com.br": "Alura",
    "github.com": "GitHub", "gitlab.com": "GitLab", "arxiv.org": "arXiv",
    "medium.com": "Medium", "open.spotify.com": "Spotify", "scielo.br": "SciELO",
}


def detectar_plataforma(url: str) -> str | None:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return None
    for dominio, nome in _PLATAFORMAS.items():
        if host == dominio or host.endswith("." + dominio):
            return nome
    return None


def categoria_padrao(tipo: str) -> str:
    return CATEGORIA_POR_TIPO.get(tipo, CategoriaVeiculo.PLATAFORMA)


# --- Páginas de autor e de veículo -------------------------------------------


def itens_visiveis(qs: QuerySet[Item], leitor) -> QuerySet[Item]:
    """Só itens que alguém registrou como público, mais os do próprio leitor.
    Um item que só existe em registros privados de outra pessoa não aparece (ADR 0021).
    Obras de um autor ligado a uma pessoa ("Sou eu", ADR 0090) são publicações: aparecem,
    desde que essa pessoa tenha cadastrado a obra ou a tenha na lista. Sem essa condição,
    quem se ligasse ao autor de uma obra privada de outra pessoa a tornava visível para todos
    (avaliação de segurança de 25/12/2026)."""
    publicacao = (Q(autorias__autor__perfil__usuario=F("criado_por"))
                  | Q(autorias__autor__perfil__usuario__registros__item=F("pk")))
    filtro = Q(registros__visibilidade=Visibilidade.PUBLICO) | publicacao
    if leitor is not None:
        filtro |= Q(registros__usuario=leitor)
    return qs.filter(filtro).distinct().prefetch_related("autorias__autor").select_related("onde")


# --- Mesclagem (admin) --------------------------------------------------------


@transaction.atomic
def mesclar_autores(destino: Autor, origens: list[Autor]) -> int:
    """Move as autorias das origens para o destino e apaga as origens."""
    movidas = 0
    for origem in origens:
        if origem.id == destino.id:
            continue
        for autoria in origem.autorias.all():
            if Autoria.objects.filter(item=autoria.item, autor=destino).exists():
                autoria.delete()
            else:
                autoria.autor = destino
                autoria.save(update_fields=["autor"])
                movidas += 1
        # Quem estava ligado à grafia apagada passa para o destino, se ele estiver livre.
        if not Perfil.objects.filter(autor=destino).exists():
            Perfil.objects.filter(autor=origem).update(autor=destino)
        origem.delete()
    return movidas


@transaction.atomic
def mesclar_veiculos(destino: Veiculo, origens: list[Veiculo]) -> int:
    movidos = 0
    for origem in origens:
        if origem.id == destino.id:
            continue
        movidos += Item.objects.filter(onde=origem).update(onde=destino)
        movidos += Item.objects.filter(editora=origem).update(editora=destino)
        origem.delete()
    return movidos
