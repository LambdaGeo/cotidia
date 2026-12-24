"""Coleções: trilhas de estudo e projetos (artigo, TCC, software, disciplina...).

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
from datetime import date, timedelta

from django.db import transaction
from django.db.models import Count, F, Max, Q, QuerySet, Sum
from django.utils import timezone

from .models import (
    CategoriaVeiculo,
    Colecao,
    Entrada,
    Registro,
    Secao,
    Sessao,
    Status,
    TipoItem,
    Visibilidade,
)
from .servicos import Invalido, NaoEncontrado, meu_registro


def minhas_colecoes(usuario) -> QuerySet[Colecao]:
    return Colecao.objects.filter(usuario=usuario)


def colecoes_publicas_de(usuario) -> QuerySet[Colecao]:
    return Colecao.objects.filter(usuario=usuario, visibilidade=Visibilidade.PUBLICO)


def criar_colecao(usuario, nome: str, descricao: str = "",
                  visibilidade: str = Visibilidade.PRIVADO) -> Colecao:
    if not nome.strip():
        raise Invalido("dê um nome à coleção")
    return Colecao.objects.create(
        usuario=usuario, nome=nome.strip(), descricao=descricao, visibilidade=visibilidade,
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


# Entradas sem seção vêm antes das seções. O SQLite já põe NULL primeiro; o PostgreSQL
# põe por último, então a regra fica explícita (ADR 0095).
SEM_SECAO_PRIMEIRO = (F("secao__ordem").asc(nulls_first=True), F("secao_id").asc(nulls_first=True))


def entradas_visiveis(colecao: Colecao, leitor) -> QuerySet[Entrada]:
    qs = (colecao.entradas.select_related("registro__item", "registro__item__onde", "secao")
          .prefetch_related("registro__topicos", "registro__item__autorias__autor")
          .order_by(*SEM_SECAO_PRIMEIRO, "ordem", "adicionada_em"))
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

    @property
    def faltam(self) -> int:
        return self.total - self.concluidos


def progresso(entradas: QuerySet[Entrada]) -> Progresso:
    """Concluídos sobre o total. Práticas não entram: não têm fim (Duolingo, conversa com IA).
    Arquivados também não: arquivar é tirar da frente (ADR 0057)."""
    conteudo = entradas.exclude(registro__item__tipo=TipoItem.PRATICA).filter(
        registro__arquivado=False)
    return Progresso(conteudo.filter(registro__status=Status.CONCLUIDO).count(), conteudo.count())


@dataclass
class Atividade:
    minutos_semana: int
    ultima: date | None


def atividade(colecao: Colecao, hoje: date | None = None) -> Atividade:
    """Tempo desta semana e a última sessão nos itens da coleção."""
    hoje = hoje or timezone.localdate()
    segunda = hoje - timedelta(days=hoje.weekday())
    s = Sessao.objects.filter(registro__entradas__colecao=colecao).aggregate(
        semana=Sum("minutos", filter=Q(data__gte=segunda)), ultima=Max("data"))
    return Atividade(s["semana"] or 0, s["ultima"])


@dataclass
class Resumo:
    """Uma coleção na página de Coleções (ADR 0085): capas, contagem por status e atividade."""
    colecao: Colecao
    capas: list
    n_itens: int
    andamento: int
    concluidos: int
    quero: int
    atividade: Atividade
    espera: int = 0

    @property
    def mais(self) -> int:
        return self.n_itens - len(self.capas)

    @property
    def partes(self) -> list[tuple[str, str, int]]:
        """(classe, rótulo, %) da barra dividida da lista compacta, na ordem do andamento."""
        if not self.n_itens:
            return []
        brutas = [("concluido", "concluídos", self.concluidos),
                  ("estudando", "em andamento", self.andamento),
                  ("pausado", "em espera", self.espera), ("quero", "quero fazer", self.quero)]
        return [(c, r, round(100 * n / self.n_itens)) for c, r, n in brutas if n]


_DONO = object()  # resumo() sem leitor: a visão do dono, como na página Coleções


def resumo(colecao: Colecao, hoje: date | None = None, capas: int = 10,
           leitor=_DONO) -> Resumo:
    """Resumo da coleção. Para quem não é dono, conta só as entradas que ele pode ver e não
    mostra o tempo de estudo: as sessões são do dono e a constância segue a escolha dele
    (ADR 0117). Sem leitor, é a visão do dono (página Coleções); visitante é leitor=None."""
    dono = leitor is _DONO or leitor == colecao.usuario
    if dono:
        ativos = colecao.entradas.filter(registro__arquivado=False)
    else:
        ativos = entradas_visiveis(colecao, leitor).filter(registro__arquivado=False)
    contagem = dict(ativos.values_list("registro__status").annotate(n=Count("id")))
    regs = [e.registro for e in ativos.select_related("registro__item", "secao")
            .order_by(SEM_SECAO_PRIMEIRO[0], "ordem", "id")[:capas]]
    return Resumo(colecao, regs, ativos.count(), contagem.get(Status.ESTUDANDO, 0),
                  contagem.get(Status.CONCLUIDO, 0), contagem.get(Status.QUERO_ESTUDAR, 0),
                  atividade(colecao, hoje) if dono else Atividade(0, None),
                  contagem.get(Status.PAUSADO, 0))


def atualizar_colecao(usuario, colecao_id: int, **campos) -> Colecao:
    c = minha_colecao(usuario, colecao_id)
    for nome, valor in campos.items():
        setattr(c, nome, valor)
    c.save()
    return c


def excluir_colecao(usuario, colecao_id: int) -> None:
    """Apaga a coleção; os registros continuam na lista do usuário."""
    minha_colecao(usuario, colecao_id).delete()


def _proxima_ordem(colecao: Colecao, secao: Secao | None) -> int:
    ultima = colecao.entradas.filter(secao=secao).aggregate(m=Max("ordem"))["m"]
    return 0 if ultima is None else ultima + 1


@transaction.atomic
def adicionar_a_colecao(usuario, colecao_id: int, registro_id: int, nota: str = "",
                        secao_id: int | None = None) -> Entrada:
    c = minha_colecao(usuario, colecao_id)
    r = meu_registro(usuario, registro_id)  # só registros do próprio dono
    secao = _secao_da_colecao(c, secao_id)
    existente = Entrada.objects.filter(colecao=c, registro=r).first()
    if existente:
        return existente
    entrada = Entrada.objects.create(
        colecao=c, registro=r, nota=nota, secao=secao, ordem=_proxima_ordem(c, secao)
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


def atualizar_entrada(usuario, entrada_id: int, *, nota: str | None = None) -> Entrada:
    e = _minha_entrada(usuario, entrada_id)
    if nota is not None:
        e.nota = nota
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
    ordem = list(e.colecao.entradas.filter(secao=e.secao))
    i = next(k for k, x in enumerate(ordem) if x.id == e.id)
    j = i + passo
    if 0 <= j < len(ordem):
        ordem[i], ordem[j] = ordem[j], ordem[i]
    for k, x in enumerate(ordem):
        if x.ordem != k:
            x.ordem = k
            x.save(update_fields=["ordem"])
    return e.colecao


# --- Seções -----------------------------------------------------------------


def _secao_da_colecao(colecao: Colecao, secao_id: int | None) -> Secao | None:
    """A seção precisa ser da mesma coleção; None significa 'sem seção'."""
    if secao_id is None:
        return None
    try:
        return colecao.secoes.get(id=secao_id)
    except Secao.DoesNotExist:
        raise NaoEncontrado("seção não encontrada") from None


def _minha_secao(usuario, secao_id: int) -> Secao:
    try:
        return Secao.objects.select_related("colecao").get(
            id=secao_id, colecao__usuario=usuario
        )
    except Secao.DoesNotExist:
        raise NaoEncontrado("seção não encontrada") from None


def _data_do_marco(ate: date | None) -> date | None:
    """Data do marco (ADR 0127): opcional, de hoje em diante, como o prazo do item (ADR 0107)."""
    if ate is not None and ate < timezone.localdate():
        raise Invalido("escolha uma data de hoje em diante")
    return ate


def criar_secao(usuario, colecao_id: int, nome: str, ate: date | None = None) -> Secao:
    """Cria a seção no fim da coleção; se já existir uma com esse nome, devolve ela
    (e dá a data a ela, se ainda não tinha)."""
    c = minha_colecao(usuario, colecao_id)
    nome = nome.strip()
    if not nome:
        raise Invalido("dê um nome à seção")
    ate = _data_do_marco(ate)
    existente = c.secoes.filter(nome__iexact=nome).first()
    if existente:
        if ate and existente.ate is None:
            existente.ate = ate
            existente.save(update_fields=["ate"])
        return existente
    ultima = c.secoes.aggregate(m=Max("ordem"))["m"]
    return Secao.objects.create(colecao=c, nome=nome, ate=ate,
                                ordem=0 if ultima is None else ultima + 1)


def datar_secao(usuario, secao_id: int, ate: date | None) -> Secao:
    """Põe, troca ou tira a data do marco (ADR 0127)."""
    s = _minha_secao(usuario, secao_id)
    s.ate = _data_do_marco(ate)
    s.save(update_fields=["ate"])
    return s


def renomear_secao(usuario, secao_id: int, nome: str) -> Secao:
    s = _minha_secao(usuario, secao_id)
    if not nome.strip():
        raise Invalido("dê um nome à seção")
    s.nome = nome.strip()
    s.save(update_fields=["nome"])
    return s


@transaction.atomic
def excluir_secao(usuario, secao_id: int) -> Colecao:
    """Apaga a seção; os itens dela vão para o fim de 'sem seção'."""
    s = _minha_secao(usuario, secao_id)
    c = s.colecao
    proxima = _proxima_ordem(c, None)
    for k, e in enumerate(s.entradas.all()):
        e.secao, e.ordem = None, proxima + k
        e.save(update_fields=["secao", "ordem"])
    s.delete()
    return c


@transaction.atomic
def mover_secao(usuario, secao_id: int, passo: int) -> Colecao:
    s = _minha_secao(usuario, secao_id)
    ordem = list(s.colecao.secoes.all())
    i = next(k for k, x in enumerate(ordem) if x.id == s.id)
    j = i + passo
    if 0 <= j < len(ordem):
        ordem[i], ordem[j] = ordem[j], ordem[i]
    for k, x in enumerate(ordem):
        if x.ordem != k:
            x.ordem = k
            x.save(update_fields=["ordem"])
    return s.colecao


def mudar_secao(usuario, entrada_id: int, secao_id: int | None) -> Entrada:
    e = _minha_entrada(usuario, entrada_id)
    destino = _secao_da_colecao(e.colecao, secao_id)
    if destino != e.secao:
        e.secao, e.ordem = destino, _proxima_ordem(e.colecao, destino)
        e.save(update_fields=["secao", "ordem"])
    return e


@dataclass
class Marco:
    """A data de uma seção (ADR 0127). Estado: "aberto" (ainda dá tempo), "cumprido" (todos
    os itens concluídos) ou "passou" (a data passou e falta item)."""

    ate: date
    estado: str
    dias: int

    @property
    def quando(self) -> str:
        if self.dias == 0:
            return "hoje"
        if self.dias == 1:
            return "amanhã"
        if self.dias < 14:
            return f"daqui a {self.dias} dias"
        return f"daqui a {self.dias // 7} semanas"


@dataclass
class Grupo:
    secao: Secao | None
    entradas: list[Entrada]

    @property
    def progresso(self) -> Progresso:
        ativos = [e for e in self.entradas if not e.registro.arquivado]
        return Progresso(
            sum(1 for e in ativos if e.registro.status == Status.CONCLUIDO),
            len(ativos),
        )

    @property
    def marco(self) -> Marco | None:
        if self.secao is None or self.secao.ate is None:
            return None
        p = self.progresso
        dias = (self.secao.ate - timezone.localdate()).days
        if p.total and p.concluidos >= p.total:
            estado = "cumprido"
        elif dias < 0:
            estado = "passou"
        else:
            estado = "aberto"
        return Marco(self.secao.ate, estado, dias)


def agrupar(colecao: Colecao, entradas: QuerySet[Entrada], incluir_vazias: bool) -> list[Grupo]:
    """Cada seção na ordem, e os itens sem seção no fim (ADR 0050). Seções vazias só para
    o dono."""
    lista = list(entradas)
    grupos = []
    for s in colecao.secoes.all():
        dela = [e for e in lista if e.secao_id == s.id]
        if dela or incluir_vazias:
            grupos.append(Grupo(s, dela))
    soltas = [e for e in lista if e.secao_id is None]
    if soltas:
        grupos.append(Grupo(None, soltas))
    return grupos


# --- Prazos no Início (adendo à ADR 0127; itens pela ADR 0129) ---------------

PRAZOS_NO_INICIO = 5
PERTO_DIAS = 14  # a menos de duas semanas, a linha fechada diz qual é


@dataclass
class Prazo:
    """Uma seção com data ou um item com "Quero terminar até", como o Início mostra. A seção
    usa a mesma conta e o mesmo estado da coleção; o item está cumprido quando concluído."""

    marco: Marco
    secao: Secao | None = None
    progresso: Progresso | None = None  # só de seção: quantos itens faltam
    registro: Registro | None = None

    @property
    def nome(self) -> str:
        return self.secao.nome if self.secao else self.registro.item.titulo


@dataclass
class Prazos:
    linhas: list[Prazo]  # ainda dá tempo ou cumprida antes da data, pela data
    mais: list[Prazo]    # linhas além das que cabem
    passaram: list[Prazo]  # a data passou e falta terminar: ficam numa linha discreta

    @property
    def total(self) -> int:
        return len(self.linhas) + len(self.mais)

    @property
    def mais_nas_colecoes(self) -> bool:
        """As que não couberam são todas seções: o link "Mais N nas coleções" serve."""
        return all(z.secao for z in self.mais)

    @property
    def proximo(self) -> Prazo | None:
        """O mais perto que ainda falta (cumpridas não contam)."""
        return next((p for p in self.linhas if p.marco.estado == "aberto"), None)

    @property
    def proximo_em(self) -> str:
        """"em 14 semanas", para a linha fechada (curta, para caber numa linha no celular)."""
        p = self.proximo
        return "" if p is None else p.marco.quando.replace("daqui a ", "em ")

    @property
    def perto(self) -> bool:
        p = self.proximo
        return p is not None and p.marco.dias < PERTO_DIAS


def _estado(cumprido: bool, dias: int) -> str | None:
    """None quando sai do Início: cumprido e a data já foi."""
    if cumprido:
        return None if dias < 0 else "cumprido"
    return "passou" if dias < 0 else "aberto"


def prazos_do_inicio(usuario, hoje: date | None = None) -> Prazos | None:
    """As seções com data das coleções da pessoa e os itens dela com "Quero terminar até", juntos
    pela data, para o bloco recolhido do Início. None quando nada conta. Só da própria pessoa (a
    coleção não tem coautor; o prazo do item é do registro dela). Arquivados ficam de fora."""
    hoje = hoje or timezone.localdate()
    ativos = Q(entradas__registro__arquivado=False)
    secoes = (
        Secao.objects.filter(colecao__usuario=usuario, ate__isnull=False)
        .select_related("colecao")
        .annotate(n_total=Count("entradas", filter=ativos),
                  n_feitos=Count("entradas", filter=ativos & Q(
                      entradas__registro__status=Status.CONCLUIDO)))
        .order_by("ate", "colecao__nome", "ordem", "id")
    )
    todos = []
    for s in secoes:
        p = Progresso(s.n_feitos, s.n_total)
        dias = (s.ate - hoje).days
        estado = _estado(bool(p.total) and p.concluidos >= p.total, dias)
        if estado:
            todos.append(Prazo(Marco(s.ate, estado, dias), secao=s, progresso=p))
    registros = (
        Registro.objects.filter(usuario=usuario, arquivado=False, terminar_ate__isnull=False)
        .select_related("item").order_by("terminar_ate", "item__titulo", "id")
    )
    for r in registros:
        dias = (r.terminar_ate - hoje).days
        estado = _estado(r.status == Status.CONCLUIDO, dias)
        if estado:
            todos.append(Prazo(Marco(r.terminar_ate, estado, dias), registro=r))
    # Pela data; no mesmo dia, as seções antes dos itens (sort estável mantém a ordem de cada um).
    todos.sort(key=lambda z: (z.marco.ate, z.secao is None))
    linhas = [z for z in todos if z.marco.estado != "passou"]
    passaram = [z for z in todos if z.marco.estado == "passou"]
    if not linhas and not passaram:
        return None
    return Prazos(linhas[:PRAZOS_NO_INICIO], linhas[PRAZOS_NO_INICIO:], passaram)


def registros_fora_da_colecao(usuario, colecao: Colecao) -> QuerySet[Registro]:
    return (
        Registro.objects.filter(usuario=usuario, arquivado=False)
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
}


def _ascii(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def _chave(entrada: Entrada, usadas: set[str]) -> str:
    return chave_bibtex(entrada.registro.item, usadas)


def chave_bibtex(item, usadas: set[str]) -> str:
    """Chave de citação "sobrenome+ano+palavra", sem repetir as já usadas."""
    autores = item.lista_autores
    primeiro_autor = autores[0].sobrenome.split()[-1] if autores else "anon"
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


def _entrada_bibtex(item) -> tuple[str, dict[str, str]]:
    """Tipo BibTeX e campos do item, com autores e veículo conforme o tipo (ADR 0021)."""
    onde = item.onde.nome if item.onde else ""
    editora = item.editora.nome if item.editora else ""
    evento = item.onde is not None and item.onde.categoria == CategoriaVeiculo.EVENTO
    tipo = _TIPO_BIBTEX.get(item.tipo, "misc")
    campos = {
        "title": "{" + _campo(item.titulo) + "}",
        "author": " and ".join(_campo(a.nome_citacao) for a in item.lista_autores),
    }
    if item.tipo == TipoItem.ARTIGO and evento:
        tipo = "inproceedings"
        campos["booktitle"] = _campo(item.titulo_obra or onde)
    elif item.tipo == TipoItem.ARTIGO:
        campos["journal"] = _campo(onde)
    elif item.tipo == TipoItem.CAPITULO:
        campos["booktitle"] = _campo(item.titulo_obra)
        campos["publisher"] = _campo(editora or onde)
    elif item.tipo == TipoItem.LIVRO:
        campos["publisher"] = _campo(editora or onde)
        campos["edition"] = _campo(item.edicao)
        campos["isbn"] = _campo(item.isbn or "")
    elif item.tipo == TipoItem.TESE:
        if item.grau == "mestrado":
            tipo = "mastersthesis"
        campos["school"] = _campo(onde)
    else:
        campos["howpublished"] = _campo(onde)
    if item.tipo == TipoItem.ARTIGO and editora and not evento:
        campos["publisher"] = _campo(editora)
    campos.update({
        "year": str(item.ano or ""),
        "volume": _campo(item.volume),
        "number": _campo(item.numero),
        "pages": re.sub(r"(?<=\d)-(?=\d)", "--", _campo(item.paginas)),
        "doi": item.doi or "",
        "url": item.url or "",
    })
    return tipo, campos


# Tipos que fazem sentido numa bibliografia: o BibTeX só aparece se houver algum.
TIPOS_BIBTEX = (TipoItem.ARTIGO, TipoItem.LIVRO, TipoItem.CAPITULO, TipoItem.TESE,
                TipoItem.DOCUMENTACAO, TipoItem.REPOSITORIO)


def bibtex(colecao: Colecao, leitor) -> str:
    """BibTeX das entradas visíveis ao leitor (sem arquivados)."""
    linhas, usadas = [], set()
    secao_atual = 0  # nenhuma ainda (None é "sem seção")
    for e in entradas_visiveis(colecao, leitor).filter(registro__arquivado=False):
        if e.secao_id != secao_atual:
            secao_atual = e.secao_id
            if e.secao is not None:
                linhas.append(f"% --- {e.secao.nome} ---")
        item = e.registro.item
        tipo, campos = _entrada_bibtex(item)
        corpo = ",\n".join(f"  {k} = {{{v}}}" for k, v in campos.items() if v)
        linhas.append(f"@{tipo}{{{_chave(e, usadas)},\n{corpo}\n}}")
    return "\n\n".join(linhas) + "\n"
