"""Referências entre itens do catálogo: o que um item cita e quem o cita (ADR 0126).

Citar é dado bibliográfico, comum a todos, como os autores: a lista vem do Crossref quando o
item tem DOI. A privacidade fica na leitura: uma ligação só aparece como ligação se o leitor
pode ver os dois itens, pela mesma regra da página do item (`servicos.item_visivel`). O que
não pode ser visto cai para o texto do Crossref, sem link, e não entra em nenhuma contagem de
"no Cotidia" nem de "citado por".

Ligar à mão (adendo de 22/12/2026): quem tem o item na biblioteca liga a outro item do catálogo
que pode ver, e só quem ligou desfaz. Uma ligação feita à mão não tem texto do Crossref: se o
leitor não pode ver o item citado, ela some por inteiro, para o título não vazar como texto.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from django.db.models import Q
from django.utils import timezone

from . import catalogo, papeis
from .models import Indicacao, Item, Referencia, Registro, TipoItem

# Onde a linha "Referências" aparece mesmo vazia, para ligar à mão: obras que citam outras.
TIPOS_COM_REFERENCIAS = (TipoItem.ARTIGO, TipoItem.LIVRO, TipoItem.CAPITULO, TipoItem.TESE,
                         TipoItem.DOCUMENTACAO, TipoItem.REPOSITORIO, TipoItem.OUTRO)


def guardar_do_crossref(item: Item, meta) -> None:
    """Troca as referências que vieram do Crossref pelas de `meta`. Sem `meta` (Crossref fora
    do ar), nada muda e o item fica para a próxima busca. Sem lista (a editora não depositou),
    o item fica marcado como buscado, para não perguntar de novo a cada edição."""
    if meta is None:
        return
    refs = meta.referencias or []
    dois = {r.doi for r in refs if r.doi}
    no_catalogo = dict(Item.objects.filter(doi__in=dois).exclude(id=item.id)
                       .values_list("doi", "id")) if dois else {}
    Referencia.objects.filter(item=item, origem=Referencia.Origem.CROSSREF).delete()
    Referencia.objects.bulk_create([
        Referencia(item=item, alvo_id=no_catalogo.get(r.doi), doi=r.doi, texto=r.texto,
                   ordem=i, origem=Referencia.Origem.CROSSREF)
        for i, r in enumerate(refs)
    ])
    Item.objects.filter(id=item.id).update(referencias_buscadas_em=timezone.now())
    item.referencias_buscadas_em = timezone.now()


def _visiveis(ids: set[int], leitor) -> set[int]:
    """Dos itens `ids`, os que `leitor` pode abrir: a mesma regra de `item_visivel`, em lote."""
    if not ids:
        return set()
    leitor = leitor if getattr(leitor, "is_authenticated", False) else None
    qs = Item.objects.filter(id__in=ids)
    if leitor is not None and papeis.e_curador(leitor):
        return set(qs.values_list("id", flat=True))
    vistos = set(catalogo.itens_visiveis(qs, leitor).values_list("id", flat=True))
    if leitor is not None:
        vistos |= set(qs.filter(Q(criado_por=leitor)).values_list("id", flat=True))
        vistos |= set(Indicacao.objects.filter(para=leitor, item_id__in=ids)
                      .values_list("item_id", flat=True))
    return vistos


@dataclass
class Linha:
    """Uma obra na lista: no catálogo (`item`) ou só em texto."""

    texto: str = ""
    doi: str = ""
    item: Item | None = None
    meu: Registro | None = None  # o registro do leitor, se a obra está na biblioteca dele
    desfazer: int | None = None  # id da ligação que o leitor fez à mão e pode desfazer


@dataclass
class Referencias:
    total: int = 0  # todas as referências do item (o texto é público, da editora)
    no_cotidia: list[Linha] = field(default_factory=list)
    so_texto: list[Linha] = field(default_factory=list)
    citado_por: list[Linha] = field(default_factory=list)
    pode_ligar: bool = False

    @property
    def vazio(self) -> bool:
        return not self.total and not self.citado_por


def _meus(leitor, item_ids: set[int]) -> dict[int, Registro]:
    if not getattr(leitor, "is_authenticated", False) or not item_ids:
        return {}
    return {r.item_id: r for r in Registro.objects.filter(usuario=leitor, item_id__in=item_ids)}


def _contaveis(refs: list[Referencia], vistos: set[int]) -> list[Referencia]:
    """As referências que o leitor pode saber que existem: as do Crossref (texto público) e as
    feitas à mão que apontam para um item que ele vê. Uma obra citada duas vezes conta uma."""
    saida, alvos = [], set()
    for r in refs:
        if r.origem == Referencia.Origem.MANUAL and r.alvo_id not in vistos:
            continue
        if r.alvo_id and r.alvo_id in alvos:
            continue
        if r.alvo_id:
            alvos.add(r.alvo_id)
        saida.append(r)
    return saida


def resumo(item: Item, leitor) -> dict:
    """Só os números, para a página do item: total, quantos no Cotidia e quantos citam."""
    refs = list(item.referencias.all())
    fontes = set(Referencia.objects.filter(alvo=item).values_list("item_id", flat=True))
    vistos = _visiveis({r.alvo_id for r in refs if r.alvo_id} | fontes, leitor)
    contaveis = _contaveis(refs, vistos)
    return {
        "total": len(contaveis),
        "no_cotidia": sum(1 for r in contaveis if r.alvo_id in vistos),
        "citado_por": len(fontes & vistos),
        "pode_ligar": pode_ligar(leitor, item),
    }


def listar(item: Item, leitor) -> Referencias:
    """A lista completa, já filtrada para `leitor` (a página de referências)."""
    refs = list(item.referencias.all())
    fontes_ids = set(Referencia.objects.filter(alvo=item).values_list("item_id", flat=True))
    vistos = _visiveis({r.alvo_id for r in refs if r.alvo_id} | fontes_ids, leitor)
    itens = Item.objects.filter(id__in=vistos).prefetch_related("autorias__autor").in_bulk()
    meus = _meus(leitor, set(itens))
    contaveis = _contaveis(refs, vistos)
    eu = getattr(leitor, "id", None) if getattr(leitor, "is_authenticated", False) else None
    saida = Referencias(total=len(contaveis), pode_ligar=pode_ligar(leitor, item))
    for r in contaveis:
        desfazer = r.id if (r.origem == Referencia.Origem.MANUAL and eu
                            and r.criado_por_id == eu) else None
        if r.alvo_id in itens:
            saida.no_cotidia.append(Linha(item=itens[r.alvo_id], meu=meus.get(r.alvo_id),
                                          desfazer=desfazer))
        else:
            saida.so_texto.append(Linha(texto=r.texto, doi=r.doi))
    for i in sorted((itens[f] for f in fontes_ids if f in itens),
                    key=lambda i: (-(i.ano or 0), i.titulo)):
        saida.citado_por.append(Linha(item=i, meu=meus.get(i.id)))
    return saida


# --- Ligar à mão ----------------------------------------------------------------


class NaoPode(Exception):
    """A ligação não pode ser feita ou desfeita (a mensagem diz por quê)."""


def pode_ligar(usuario, item: Item) -> bool:
    """Quem tem o item na biblioteca pode ligar referências a ele."""
    return (getattr(usuario, "is_authenticated", False)
            and Registro.objects.filter(usuario=usuario, item=item).exists())


def candidatos(usuario, item: Item, texto: str, limite: int = 10) -> list[Item]:
    """Itens do catálogo que o usuário vê e que o título (ou o DOI) encontra, menos o próprio
    item e os que ele já cita."""
    palavras = texto.split()[:8]
    if not palavras:
        return []
    from . import crossref  # o mesmo normalizador do cadastro

    doi = crossref.normalizar_doi(texto)
    filtro = Q(doi=doi) if doi else Q()
    if not doi:
        for p in palavras:
            filtro &= Q(titulo__icontains=p)
    ja = set(item.referencias.exclude(alvo=None).values_list("alvo_id", flat=True)) | {item.id}
    ids = set(Item.objects.filter(filtro).exclude(id__in=ja)
              .values_list("id", flat=True)[:200])
    vistos = _visiveis(ids, usuario)
    return list(Item.objects.filter(id__in=vistos).prefetch_related("autorias__autor")
                .order_by("titulo")[:limite])


def parece_codigo(texto: str) -> bool:
    """O que foi buscado é um DOI, um ISBN ou um link (e não um título)?"""
    from . import crossref
    from . import isbn as isbn_mod

    t = texto.strip()
    return bool(crossref.normalizar_doi(t) or isbn_mod.normalizar_isbn(t)
                or t.lower().startswith(("http://", "https://")))


def ligar(usuario, item: Item, alvo_id: int) -> Referencia:
    if not pode_ligar(usuario, item):
        raise NaoPode("Só quem tem o item na biblioteca liga referências a ele.")
    if alvo_id == item.id or alvo_id not in _visiveis({alvo_id}, usuario):
        raise NaoPode("Não achei esse item no catálogo.")
    if item.referencias.filter(alvo_id=alvo_id).exists():
        raise NaoPode("Esse item já está nas referências.")
    alvo = Item.objects.get(id=alvo_id)
    ordem = (item.referencias.order_by("-ordem").values_list("ordem", flat=True).first() or 0) + 1
    return Referencia.objects.create(item=item, alvo=alvo, doi=alvo.doi or "", ordem=ordem,
                                     origem=Referencia.Origem.MANUAL, criado_por=usuario)


def desligar(usuario, ref_id: int) -> Item:
    """Desfaz uma ligação feita à mão, só por quem a fez (ou pela curadoria)."""
    ref = Referencia.objects.filter(id=ref_id, origem=Referencia.Origem.MANUAL).first()
    if ref is None or not getattr(usuario, "is_authenticated", False) or (
            ref.criado_por_id != usuario.id and not papeis.e_curador(usuario)):
        raise NaoPode("Não achei essa ligação.")
    item = ref.item
    ref.delete()
    return item
