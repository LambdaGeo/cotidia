"""Desafio da semana em dupla (ADR 0078).

Dois amigos mútuos combinam "os dois estudam N dias por semana". Os dois cumprem ou os dois
não cumprem: é cooperação, não ranking. O progresso não é guardado; sai das sessões. O desafio
se renova toda semana até um dos dois encerrar.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from django.db.models import Q
from django.utils import timezone

from .estudo import inicio_da_semana
from .models import Desafio, Seguir, Sessao
from .servicos import Invalido, perfil_publico

MIN_DIAS, MAX_DIAS = 3, 7
MAX_POR_PESSOA = 3


def _abertos(usuario):
    """Pendentes desta semana e ativos em que a pessoa está."""
    seg = inicio_da_semana(timezone.localdate())
    pendente_valido = Q(status=Desafio.Status.PENDENTE, criado_em__date__gte=seg)
    return Desafio.objects.filter(Q(proponente=usuario) | Q(convidado=usuario)).filter(
        Q(status=Desafio.Status.ATIVO) | pendente_valido)


def _mutuos(a, b) -> bool:
    return (Seguir.objects.filter(seguidor=a, seguido=b).exists()
            and Seguir.objects.filter(seguidor=b, seguido=a).exists())


def entre(a, b):
    """O desafio aberto entre duas pessoas, se houver."""
    return _abertos(a).filter(Q(proponente=b) | Q(convidado=b)).first()


def propor(usuario, username: str, dias: int) -> Desafio:
    outro = perfil_publico(username).usuario
    if outro == usuario:
        raise Invalido("o desafio é com outra pessoa")
    if not MIN_DIAS <= int(dias) <= MAX_DIAS:
        raise Invalido(f"a meta vai de {MIN_DIAS} a {MAX_DIAS} dias")
    if not _mutuos(usuario, outro):
        raise Invalido("desafios são entre amigos que se seguem nos dois sentidos")
    if entre(usuario, outro):
        raise Invalido("vocês já têm um desafio")
    if _abertos(usuario).count() >= MAX_POR_PESSOA or _abertos(outro).count() >= MAX_POR_PESSOA:
        raise Invalido(f"cada pessoa pode ter até {MAX_POR_PESSOA} desafios")
    return Desafio.objects.create(proponente=usuario, convidado=outro, dias=int(dias))


def _inicio_possivel(dias: int, hoje: date) -> date:
    """Esta semana, se ainda dá para cumprir; senão, a próxima segunda."""
    seg = inicio_da_semana(hoje)
    restantes = 7 - hoje.weekday()
    return seg if restantes >= dias else seg + timedelta(days=7)


def responder(usuario, desafio_id: int, aceitar: bool) -> Desafio:
    d = _abertos(usuario).get(id=desafio_id, convidado=usuario, status=Desafio.Status.PENDENTE)
    if aceitar:
        d.status, d.inicio = Desafio.Status.ATIVO, _inicio_possivel(d.dias, timezone.localdate())
    else:
        d.status, d.encerrado_em = Desafio.Status.RECUSADO, timezone.localdate()
    d.save()
    return d


def encerrar(usuario, desafio_id: int) -> None:
    """Qualquer um dos dois encerra um ativo; quem propôs cancela um pendente."""
    d = _abertos(usuario).get(id=desafio_id)
    d.status, d.encerrado_em = Desafio.Status.ENCERRADO, timezone.localdate()
    d.save()


@dataclass
class Andamento:
    """Como vai um desafio, do ponto de vista de quem olha."""

    desafio: Desafio
    parceiro: object
    pendente: bool
    para_mim: bool  # convite que eu preciso responder
    comeca_em: date | None  # aceito, mas começa só na próxima segunda
    meus: list[bool]
    dele: list[bool]
    faltam: int  # dias que ainda restam na semana, contando hoje
    sequencia: int  # semanas seguidas cumpridas pelos dois
    semana_passada: bool | None  # resultado da semana anterior, se o desafio já valia
    parceiro_hoje: bool
    eu_hoje: bool

    @property
    def meu_n(self) -> int:
        return sum(self.meus)

    @property
    def dele_n(self) -> int:
        return sum(self.dele)

    @property
    def cumprido(self) -> bool:
        return self.meu_n >= self.desafio.dias and self.dele_n >= self.desafio.dias

    @property
    def impossivel(self) -> bool:
        return (self.meu_n + self.faltam < self.desafio.dias
                or self.dele_n + self.faltam < self.desafio.dias)

    @property
    def letras(self) -> list[tuple[str, bool, bool, str]]:
        """(letra, eu, ele, "hoje"/"futuro"/"") de seg a dom."""
        hoje = 7 - self.faltam
        return [(letra, m, d, "hoje" if i == hoje else "futuro" if i > hoje else "")
                for i, (letra, m, d) in enumerate(zip("STQQSSD", self.meus, self.dele,
                                                      strict=True))]


def _dias_por_semana(uids, desde: date, ate: date) -> dict:
    """{(uid, segunda): n de dias estudados}."""
    contagem: dict = {}
    for uid, d in (Sessao.objects.filter(usuario_id__in=uids, data__gte=desde, data__lte=ate)
                   .values_list("usuario_id", "data").distinct()):
        chave = (uid, inicio_da_semana(d))
        contagem[chave] = contagem.get(chave, 0) + 1
    return contagem


def andamentos(usuario, com=None, hoje: date | None = None) -> list[Andamento]:
    """Os desafios abertos da pessoa (ou só o com `com`), prontos para mostrar."""
    hoje = hoje or timezone.localdate()
    seg = inicio_da_semana(hoje)
    qs = _abertos(usuario).select_related("proponente__perfil", "convidado__perfil")
    if com is not None:
        qs = qs.filter(Q(proponente=com) | Q(convidado=com))
    lista = []
    for d in qs.order_by("-status", "criado_em"):
        parceiro = d.convidado if d.proponente_id == usuario.id else d.proponente
        dias_semana = {}
        for uid, dia in (Sessao.objects.filter(usuario_id__in=[usuario.id, parceiro.id],
                                               data__gte=seg, data__lte=hoje)
                         .values_list("usuario_id", "data").distinct()):
            dias_semana.setdefault(uid, set()).add(dia)
        semana = [seg + timedelta(days=i) for i in range(7)]
        sequencia, passada = 0, None
        valendo = d.status == Desafio.Status.ATIVO and d.inicio and d.inicio <= seg
        if d.status == Desafio.Status.ATIVO and d.inicio and d.inicio < seg:
            n = _dias_por_semana([usuario.id, parceiro.id], d.inicio, seg - timedelta(days=1))
            s = seg - timedelta(days=7)
            while s >= d.inicio:
                ok = (n.get((usuario.id, s), 0) >= d.dias and n.get((parceiro.id, s), 0) >= d.dias)
                if passada is None:
                    passada = ok
                if not ok:
                    break
                sequencia += 1
                s -= timedelta(days=7)
        meus = [x in dias_semana.get(usuario.id, set()) for x in semana]
        dele = [x in dias_semana.get(parceiro.id, set()) for x in semana]
        a = Andamento(
            desafio=d, parceiro=parceiro, pendente=d.status == Desafio.Status.PENDENTE,
            para_mim=d.status == Desafio.Status.PENDENTE and d.convidado_id == usuario.id,
            comeca_em=d.inicio if d.inicio and d.inicio > seg else None,
            meus=meus if valendo else [False] * 7, dele=dele if valendo else [False] * 7,
            faltam=7 - hoje.weekday(), sequencia=sequencia, semana_passada=passada,
            parceiro_hoje=hoje in dias_semana.get(parceiro.id, set()),
            eu_hoje=hoje in dias_semana.get(usuario.id, set()))
        if valendo and a.cumprido:
            a.sequencia += 1
        lista.append(a)
    return lista
