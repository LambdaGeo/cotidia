"""Coleções: trilhas de estudo e projetos de escrita.

Regras de autorização:
- Só o dono vê uma coleção privada; para os outros ela "não existe" (404).
- Só o dono altera a coleção e as entradas dela.
- Só entram numa coleção registros do próprio dono.
- Numa coleção pública vista por outra pessoa, entradas de registros privados
  continuam escondidas.
"""

import re
import unicodedata
from dataclasses import dataclass

from django.db import transaction
from django.db.models import Max, QuerySet

from .models import Colecao, Entrada, Registro, Situacao, Status, TipoItem, Visibilidade
from .servicos import Invalido, NaoEncontrado, meu_registro


def minhas_colecoes(usuario) -> QuerySet[Colecao]:
    return Colecao.objects.filter(usuario=usuario)


def colecoes_publicas_de(usuario) -> QuerySet[Colecao]:
    return Colecao.objects.filter(usuario=usuario, visibilidade=Visibilidade.PUBLICO)


def criar_colecao(usuario, nome: str, tipo: str, descricao: str = "",
                  visibilidade: str = Visibilidade.PRIVADO) -> Colecao:
    if not nome.strip():
        raise Invalido("dê um nome à coleção")
    return Colecao.objects.create(
        usuario=usuario, nome=nome.strip(), tipo=tipo, descricao=descricao,
        visibilidade=visibilidade,
    )


def minha_colecao(usuario, colecao_id: int) -> Colecao:
    try:
        return Colecao.objects.get(id=colecao_id, usuario=usuario)
    except Colecao.DoesNotExist:
        raise NaoEncontrado("coleção não encontrada") from None


def colecao_visivel(leitor, colecao_id: int) -> Colecao:
    """A coleção como `leitor` pode vê-la: a própria, ou uma pública de outra pessoa."""
    try:
        c = Colecao.objects.select_related("usuario").get(id=colecao_id)
    except Colecao.DoesNotExist:
        raise NaoEncontrado("coleção não encontrada") from None
    if c.usuario != leitor and not c.publica:
        raise NaoEncontrado("coleção não encontrada")
    return c


def entradas_visiveis(colecao: Colecao, leitor) -> QuerySet[Entrada]:
    qs = colecao.entradas.select_related("registro__item").prefetch_related("registro__topicos")
    if leitor != colecao.usuario:
        qs = qs.filter(registro__visibilidade=Visibilidade.PUBLICO)
    return qs


@dataclass
class Progresso:
    concluidos: int
    total: int

    @property
    def percentual(self) -> int:
        return round(100 * self.concluidos / self.total) if self.total else 0


def progresso(entradas: QuerySet[Entrada]) -> Progresso:
    return Progresso(entradas.filter(registro__status=Status.CONCLUIDO).count(), entradas.count())


def atualizar_colecao(usuario, colecao_id: int, **campos) -> Colecao:
    c = minha_colecao(usuario, colecao_id)
    for nome, valor in campos.items():
        setattr(c, nome, valor)
    c.save()
    return c


def excluir_colecao(usuario, colecao_id: int) -> None:
    """Apaga a coleção; os registros continuam na lista do usuário."""
    minha_colecao(usuario, colecao_id).delete()


@transaction.atomic
def adicionar_a_colecao(usuario, colecao_id: int, registro_id: int, nota: str = "") -> Entrada:
    c = minha_colecao(usuario, colecao_id)
    r = meu_registro(usuario, registro_id)  # só registros do próprio dono
    existente = Entrada.objects.filter(colecao=c, registro=r).first()
    if existente:
        return existente
    ultima = c.entradas.aggregate(m=Max("ordem"))["m"]
    entrada = Entrada.objects.create(
        colecao=c, registro=r, nota=nota, ordem=0 if ultima is None else ultima + 1
    )
    c.save(update_fields=["atualizado_em"])
    return entrada


def _minha_entrada(usuario, entrada_id: int) -> Entrada:
    try:
        return Entrada.objects.select_related("colecao").get(
            id=entrada_id, colecao__usuario=usuario
        )
    except Entrada.DoesNotExist:
        raise NaoEncontrado("entrada não encontrada") from None


def atualizar_entrada(usuario, entrada_id: int, *, nota: str | None = None,
                      situacao: str | None = None) -> Entrada:
    e = _minha_entrada(usuario, entrada_id)
    if situacao is not None and situacao not in Situacao.values:
        raise Invalido("situação inválida")
    if nota is not None:
        e.nota = nota
    if situacao is not None:
        e.situacao = situacao
    e.save()
    return e


def remover_entrada(usuario, entrada_id: int) -> Colecao:
    e = _minha_entrada(usuario, entrada_id)
    c = e.colecao
    e.delete()
    return c


@transaction.atomic
def mover_entrada(usuario, entrada_id: int, passo: int) -> Colecao:
    """Sobe (passo=-1) ou desce (passo=+1) uma posição na ordem da coleção."""
    e = _minha_entrada(usuario, entrada_id)
    ordem = list(e.colecao.entradas.all())
    i = next(k for k, x in enumerate(ordem) if x.id == e.id)
    j = i + passo
    if 0 <= j < len(ordem):
        ordem[i], ordem[j] = ordem[j], ordem[i]
    for k, x in enumerate(ordem):
        if x.ordem != k:
            x.ordem = k
            x.save(update_fields=["ordem"])
    return e.colecao


def registros_fora_da_colecao(usuario, colecao: Colecao) -> QuerySet[Registro]:
    return (
        Registro.objects.filter(usuario=usuario)
        .exclude(entradas__colecao=colecao)
        .select_related("item")
        .order_by("item__titulo")
    )


# --- BibTeX -----------------------------------------------------------------

_TIPO_BIBTEX = {
    TipoItem.ARTIGO: "article",
    TipoItem.LIVRO: "book",
    TipoItem.CAPITULO: "incollection",
    TipoItem.TESE: "phdthesis",
    TipoItem.DISSERTACAO: "mastersthesis",
}


def _ascii(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def _chave(entrada: Entrada, usadas: set[str]) -> str:
    item = entrada.registro.item
    primeiro_autor = (item.autores.split(",")[0].split() or ["anon"])[-1]
    palavra = next((p for p in re.findall(r"\w+", _ascii(item.titulo)) if len(p) > 3), "item")
    base = re.sub(r"\W", "", _ascii(f"{primeiro_autor}{item.ano or ''}{palavra}")).lower()
    chave, n = base, 1
    while chave in usadas:
        n += 1
        chave = f"{base}{n}"
    usadas.add(chave)
    return chave


def _campo(valor: str) -> str:
    return valor.replace("\\", "").replace("{", "").replace("}", "")


def bibtex(colecao: Colecao, leitor) -> str:
    """BibTeX das entradas visíveis ao leitor, sem as referências descartadas."""
    linhas, usadas = [], set()
    for e in entradas_visiveis(colecao, leitor).exclude(situacao=Situacao.DESCARTADA):
        item = e.registro.item
        campos = {
            "title": "{" + _campo(item.titulo) + "}",
            "author": " and ".join(_campo(a.strip()) for a in item.autores.split(",") if a.strip()),
            "year": str(item.ano or ""),
            "doi": item.doi or "",
            "url": item.url or "",
        }
        corpo = ",\n".join(f"  {k} = {{{v}}}" for k, v in campos.items() if v)
        tipo = _TIPO_BIBTEX.get(item.tipo, "misc")
        linhas.append(f"@{tipo}{{{_chave(e, usadas)},\n{corpo}\n}}")
    return "\n\n".join(linhas) + "\n"
