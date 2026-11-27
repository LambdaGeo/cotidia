"""Sessões de estudo, cronômetro, meta semanal, ofensiva e números do dashboard.

Tudo aqui é pessoal: nenhuma função expõe sessões de um usuário a outro.

A ofensiva conta SEMANAS seguidas com a meta cumprida (segunda a domingo), e não
dias: estudo acadêmico é irregular, e uma semana de banca não deveria zerar meses
de constância. A semana corrente entra na conta assim que a meta é batida; até lá,
ela ainda não quebra a sequência.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from .models import Cronometro, MetaEstudo, Sessao, TipoMeta
from .servicos import Invalido, NaoEncontrado, meu_registro

MAX_MINUTOS = 720  # 12 h: acima disso, quase certamente esqueceram o cronômetro ligado


# --- Sessões ----------------------------------------------------------------


def registrar_sessao(usuario, registro_id: int, minutos: int, data: date | None = None,
                     nota: str = "") -> Sessao:
    r = meu_registro(usuario, registro_id)
    if not 1 <= minutos <= MAX_MINUTOS:
        raise Invalido(f"a sessão deve ter entre 1 e {MAX_MINUTOS} minutos")
    hoje = timezone.localdate()
    data = data or hoje
    if data > hoje:
        raise Invalido("a sessão não pode ser no futuro")
    return Sessao.objects.create(usuario=usuario, registro=r, data=data, minutos=minutos,
                                 nota=nota[:500])


def remover_sessao(usuario, sessao_id: int) -> None:
    if not Sessao.objects.filter(id=sessao_id, usuario=usuario).delete()[0]:
        raise NaoEncontrado("sessão não encontrada")


def sessoes_do_registro(usuario, registro_id: int, limite: int = 10):
    return Sessao.objects.filter(usuario=usuario, registro_id=registro_id)[:limite]


def minutos_por_registro(usuario) -> dict[int, int]:
    linhas = (Sessao.objects.filter(usuario=usuario).values("registro_id")
              .annotate(total=Sum("minutos")))
    return {x["registro_id"]: x["total"] for x in linhas}


# --- Cronômetro -------------------------------------------------------------


def cronometro_ativo(usuario) -> Cronometro | None:
    return Cronometro.objects.select_related("registro__item").filter(usuario=usuario).first()


@transaction.atomic
def iniciar_cronometro(usuario, registro_id: int, agora: datetime | None = None) -> Cronometro:
    """Começa a contar. Se já havia outro rodando, ele é encerrado e salvo antes."""
    r = meu_registro(usuario, registro_id)
    agora = agora or timezone.now()
    parar_cronometro(usuario, agora=agora)
    return Cronometro.objects.create(usuario=usuario, registro=r, inicio=agora)


@transaction.atomic
def parar_cronometro(usuario, nota: str = "", agora: datetime | None = None) -> Sessao | None:
    """Encerra o cronômetro e grava a sessão. Menos de 1 minuto é descartado."""
    c = Cronometro.objects.filter(usuario=usuario).first()
    if not c:
        return None
    agora = agora or timezone.now()
    minutos = min(int((agora - c.inicio).total_seconds() // 60), MAX_MINUTOS)
    c.delete()
    if minutos < 1:
        return None
    return Sessao.objects.create(
        usuario=usuario, registro=c.registro, data=timezone.localdate(c.inicio),
        minutos=minutos, nota=nota[:500],
    )


# --- Meta e ofensiva --------------------------------------------------------


def meta_de(usuario) -> MetaEstudo:
    return MetaEstudo.objects.get_or_create(usuario=usuario)[0]


def definir_meta(usuario, tipo: str, valor: int) -> MetaEstudo:
    if tipo not in TipoMeta.values:
        raise Invalido("tipo de meta inválido")
    limite = 7 if tipo == TipoMeta.DIAS else 10080
    if not 1 <= valor <= limite:
        raise Invalido(f"a meta deve ficar entre 1 e {limite}")
    m = meta_de(usuario)
    m.tipo, m.valor = tipo, valor
    m.save()
    return m


def inicio_da_semana(d: date) -> date:
    return d - timedelta(days=d.weekday())


@dataclass
class Semana:
    inicio: date
    dias: int
    minutos: int
    meta: MetaEstudo

    @property
    def fim(self) -> date:
        return self.inicio + timedelta(days=6)

    @property
    def feito(self) -> int:
        return self.dias if self.meta.tipo == TipoMeta.DIAS else self.minutos

    @property
    def cumprida(self) -> bool:
        return self.feito >= self.meta.valor

    @property
    def percentual(self) -> int:
        return min(100, round(100 * self.feito / self.meta.valor))


def _semanas(usuario, ate: date, quantas: int) -> list[Semana]:
    """As `quantas` semanas que terminam na semana de `ate`, da mais antiga à atual."""
    meta = meta_de(usuario)
    atual = inicio_da_semana(ate)
    primeira = atual - timedelta(weeks=quantas - 1)
    dias, minutos = defaultdict(set), defaultdict(int)
    for d, m in Sessao.objects.filter(usuario=usuario, data__gte=primeira,
                                      data__lte=atual + timedelta(days=6)
                                      ).values_list("data", "minutos"):
        s = inicio_da_semana(d)
        dias[s].add(d)
        minutos[s] += m
    return [
        Semana(s, len(dias[s]), minutos[s], meta)
        for s in (primeira + timedelta(weeks=k) for k in range(quantas))
    ]


@dataclass
class Ofensiva:
    semanas: int
    semana_atual: Semana


def ofensiva(usuario, hoje: date | None = None, horizonte: int = 104) -> Ofensiva:
    hoje = hoje or timezone.localdate()
    semanas = _semanas(usuario, hoje, horizonte)
    atual = semanas[-1]
    anteriores = semanas[:-1]
    n = 1 if atual.cumprida else 0
    for s in reversed(anteriores):
        if not s.cumprida:
            break
        n += 1
    return Ofensiva(n, atual)


# --- Dashboard --------------------------------------------------------------


@dataclass
class Painel:
    ofensiva: Ofensiva
    semanas: list[Semana]
    total_minutos: int
    por_item: list[tuple[str, int, int]]  # (título, registro_id, minutos)
    por_topico: list[tuple[str, int]]
    por_colecao: list[tuple[str, int, int]]  # (nome, colecao_id, minutos)


def painel(usuario, hoje: date | None = None, semanas: int = 12) -> Painel:
    hoje = hoje or timezone.localdate()
    qs = Sessao.objects.filter(usuario=usuario)
    por_item = (qs.values("registro_id", "registro__item__titulo")
                .annotate(t=Sum("minutos")).order_by("-t")[:10])
    por_topico = (qs.filter(registro__topicos__isnull=False)
                  .values("registro__topicos__nome").annotate(t=Sum("minutos")).order_by("-t"))
    por_colecao = (qs.filter(registro__entradas__colecao__usuario=usuario)
                   .values("registro__entradas__colecao_id", "registro__entradas__colecao__nome")
                   .annotate(t=Sum("minutos")).order_by("-t"))
    return Painel(
        ofensiva=ofensiva(usuario, hoje),
        semanas=_semanas(usuario, hoje, semanas),
        total_minutos=qs.aggregate(t=Sum("minutos"))["t"] or 0,
        por_item=[(x["registro__item__titulo"], x["registro_id"], x["t"]) for x in por_item],
        por_topico=[(x["registro__topicos__nome"], x["t"]) for x in por_topico],
        por_colecao=[(x["registro__entradas__colecao__nome"],
                      x["registro__entradas__colecao_id"], x["t"]) for x in por_colecao],
    )


def horas(minutos: int) -> str:
    """125 -> '2h05'; 40 -> '40 min'."""
    if minutos < 60:
        return f"{minutos} min"
    return f"{minutos // 60}h{minutos % 60:02d}"
