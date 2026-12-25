"""Revisão de cartões como hábito (ADR 0131).

A revisão vira uma prática como as outras: um item "Revisão de cartões", privado, da própria
pessoa. O tempo de cada rodada entra sozinho como sessão desse item, somada numa sessão por
dia. Assim a revisão aparece em Hábitos de hoje (com a meta do hábito), na semana, na ofensiva
e no Progresso sem nenhum caso especial. Vale para todos os cartões, com ou sem item de origem.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from django.db.models import F, Sum
from django.db.models.functions import Least
from django.utils import timezone

from .models import (
    Cartao,
    Cronometro,
    Item,
    Registro,
    Sessao,
    Status,
    TipoItem,
    Visibilidade,
)
from .servicos import perfil_de

TITULO = "Revisão de cartões"
# Menos que isso no envio não grava (abriu e saiu). Acima, arredonda para o minuto mais
# próximo, com 1 minuto no mínimo.
SEGUNDOS_MIN = 30
# Um envio nunca passa disso: o navegador manda só o tempo ativo desde o último envio.
SEGUNDOS_MAX = 2 * 3600
PREFIXO_NOTA = "Cartões revisados hoje:"  # o mesmo em diario._NOTA_AUTOMATICA
TOPICOS_NA_NOTA = 5


def registro_da_revisao(usuario, criar: bool = False) -> Registro | None:
    """A prática "Revisão de cartões" da pessoa; com `criar`, cria na primeira vez."""
    perfil = perfil_de(usuario)
    r = perfil.registro_revisao
    if r is not None and r.usuario_id == usuario.id:
        return r
    if not criar:
        return None
    item = Item.objects.create(titulo=TITULO, tipo=TipoItem.PRATICA, criado_por=usuario)
    r = Registro.objects.create(usuario=usuario, item=item, status=Status.ESTUDANDO,
                                visibilidade=Visibilidade.PRIVADO,
                                iniciado_em=timezone.localdate())
    perfil.registro_revisao = r
    perfil.save(update_fields=["registro_revisao"])
    return r


def nota_do_dia(usuario, hoje: date | None = None) -> str:
    """'Cartões revisados hoje: 34 (inglês 20, haskell 14).' Conta cada cartão uma vez, pela
    primeira resposta do dia; um cartão com dois tópicos conta nos dois."""
    hoje = hoje or timezone.localdate()
    revisados = list(Cartao.objects.filter(usuario=usuario, revisado_em__date=hoje)
                     .prefetch_related("topicos"))
    if not revisados:
        return ""
    por_topico: Counter[str] = Counter()
    for c in revisados:
        nomes = [t.nome for t in c.topicos.all()] or ["sem tópico"]
        por_topico.update(nomes)
    partes = [f"{nome} {n}" for nome, n in
              sorted(por_topico.items(), key=lambda x: (-x[1], x[0]))[:TOPICOS_NA_NOTA]]
    if len(por_topico) > TOPICOS_NA_NOTA:
        partes.append("outros")
    return f"{PREFIXO_NOTA} {len(revisados)} ({', '.join(partes)})."


def minutos_hoje(usuario, hoje: date | None = None) -> int:
    r = registro_da_revisao(usuario)
    if r is None:
        return 0
    hoje = hoje or timezone.localdate()
    return (Sessao.objects.filter(usuario=usuario, registro=r, data=hoje)
            .aggregate(t=Sum("minutos"))["t"] or 0)


def cronometro_contando(usuario) -> Cronometro | None:
    """Um cronômetro rodando (sem pausa) já conta este tempo: a revisão não grava à parte."""
    c = Cronometro.objects.select_related("registro__item").filter(usuario=usuario).first()
    return None if c is None or c.pausado else c


@dataclass
class Resultado:
    gravou: bool
    minutos_hoje: int
    motivo: str = ""  # "cronometro" ou "pouco" quando não gravou
    registro: Registro | None = None


def registrar_tempo(usuario, segundos: int, agora: datetime | None = None,
                    conferir_cronometro: bool = True) -> Resultado:
    """Soma o tempo ativo de uma rodada à sessão de hoje da "Revisão de cartões".

    `agora` é a hora da rodada; numa rodada guardada sem rede (ADR 0133), o tempo vai para o
    dia dela. Para um envio atrasado, o cronômetro de agora não diz nada sobre aquela hora:
    quem chama passa `conferir_cronometro=False`.

    Sem transação: no SQLite, uma transação que lê e depois escreve recebe "database is
    locked" na hora se a resposta do último cartão estiver sendo gravada ao mesmo tempo.
    A soma é um UPDATE só (F), que não perde minutos se dois envios se cruzarem."""
    from .estudo import MAX_MINUTOS, _avancar

    segundos = max(0, min(int(segundos), SEGUNDOS_MAX))
    if conferir_cronometro and cronometro_contando(usuario):
        return Resultado(False, minutos_hoje(usuario), "cronometro",
                         registro_da_revisao(usuario))
    if segundos < SEGUNDOS_MIN:
        return Resultado(False, minutos_hoje(usuario), "pouco", registro_da_revisao(usuario))
    minutos = max(1, round(segundos / 60))
    agora = agora or timezone.now()
    hoje = timezone.localdate(agora)
    r = registro_da_revisao(usuario, criar=True)
    s = (Sessao.objects.filter(usuario=usuario, registro=r, data=hoje)
         .order_by("-criada_em", "-id").first())
    if s is None:
        _avancar(r, hoje, None)
        s = Sessao.objects.create(usuario=usuario, registro=r, data=hoje,
                                  minutos=min(minutos, MAX_MINUTOS),
                                  inicio=agora - timedelta(minutes=minutos))
    else:
        Sessao.objects.filter(pk=s.pk).update(minutos=Least(F("minutos") + minutos, MAX_MINUTOS))
    # A nota é escrita sozinha; se a pessoa escreveu outra coisa, fica a dela.
    if not s.nota or s.nota.startswith(PREFIXO_NOTA):
        Sessao.objects.filter(pk=s.pk).update(nota=nota_do_dia(usuario, hoje))
    return Resultado(True, minutos_hoje(usuario, hoje), "", r)
