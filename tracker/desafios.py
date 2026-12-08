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
from .models import Desafio, Registro, Seguir, Sessao, Status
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


def itens_para_desafio(usuario):
    """Itens que podem entrar num desafio por item: os que a pessoa está estudando ou quer."""
    return (Registro.objects.filter(usuario=usuario, arquivado=False,
                                    status__in=[Status.ESTUDANDO, Status.QUERO_ESTUDAR])
            .select_related("item").order_by("item__titulo"))


def _meu_registro(usuario, registro_id) -> Registro:
    try:
        return itens_para_desafio(usuario).get(id=int(registro_id))
    except (Registro.DoesNotExist, ValueError, TypeError):
        raise Invalido("escolha um item seu que esteja em andamento") from None


def propor(usuario, username: str, dias: int, registro_id=None) -> Desafio:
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
    registro = _meu_registro(usuario, registro_id) if registro_id else None
    return Desafio.objects.create(
        proponente=usuario, convidado=outro, dias=int(dias), registro_proponente=registro,
        escopo=Desafio.Escopo.ITEM if registro else Desafio.Escopo.TUDO)


def _inicio_possivel(dias: int, hoje: date) -> date:
    """Esta semana, se ainda dá para cumprir; senão, a próxima segunda."""
    seg = inicio_da_semana(hoje)
    restantes = 7 - hoje.weekday()
    return seg if restantes >= dias else seg + timedelta(days=7)


def responder(usuario, desafio_id: int, aceitar: bool, registro_id=None) -> Desafio:
    d = _abertos(usuario).get(id=desafio_id, convidado=usuario, status=Desafio.Status.PENDENTE)
    if aceitar and d.escopo == Desafio.Escopo.ITEM:
        d.registro_convidado = _meu_registro(usuario, registro_id)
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
    meu_registro: Registro | None = None
    dele_registro: Registro | None = None

    @property
    def por_item(self) -> bool:
        return self.desafio.escopo == Desafio.Escopo.ITEM

    @property
    def juntos(self) -> bool:
        """Os dois escolheram o mesmo item do catálogo: lendo juntos."""
        return bool(self.meu_registro and self.dele_registro
                    and self.meu_registro.item_id == self.dele_registro.item_id)

    @property
    def falta_meu(self) -> int:
        return max(0, self.desafio.dias - self.meu_n)

    @property
    def falta_dele(self) -> int:
        return max(0, self.desafio.dias - self.dele_n)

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


def _dias(d: Desafio, uid: int, registro_id, desde: date, ate: date) -> set[date]:
    """Dias em que a pessoa estudou o que conta no desafio (tudo, ou só o item escolhido)."""
    qs = Sessao.objects.filter(usuario_id=uid, data__gte=desde, data__lte=ate)
    if d.escopo == Desafio.Escopo.ITEM:
        if not registro_id:
            return set()
        qs = qs.filter(registro_id=registro_id)
    return set(qs.values_list("data", flat=True))


def andamentos(usuario, com=None, hoje: date | None = None) -> list[Andamento]:
    """Os desafios abertos da pessoa (ou só o com `com`), prontos para mostrar."""
    hoje = hoje or timezone.localdate()
    seg = inicio_da_semana(hoje)
    qs = _abertos(usuario).select_related("proponente__perfil", "convidado__perfil",
                                          "registro_proponente__item",
                                          "registro_convidado__item")
    if com is not None:
        qs = qs.filter(Q(proponente=com) | Q(convidado=com))
    lista = []
    for d in qs.order_by("-status", "criado_em"):
        eu_propus = d.proponente_id == usuario.id
        parceiro = d.convidado if eu_propus else d.proponente
        meu_reg = d.registro_proponente if eu_propus else d.registro_convidado
        dele_reg = d.registro_convidado if eu_propus else d.registro_proponente
        desde = min(d.inicio or seg, seg)
        meus_dias = _dias(d, usuario.id, meu_reg and meu_reg.id, desde, hoje)
        dele_dias = _dias(d, parceiro.id, dele_reg and dele_reg.id, desde, hoje)
        semana = [seg + timedelta(days=i) for i in range(7)]
        sequencia, passada = 0, None
        valendo = d.status == Desafio.Status.ATIVO and d.inicio and d.inicio <= seg
        if valendo:
            s_ = seg - timedelta(days=7)
            while s_ >= d.inicio:
                fim = s_ + timedelta(days=6)
                ok = (sum(s_ <= x <= fim for x in meus_dias) >= d.dias
                      and sum(s_ <= x <= fim for x in dele_dias) >= d.dias)
                if passada is None:
                    passada = ok
                if not ok:
                    break
                sequencia += 1
                s_ -= timedelta(days=7)
        a = Andamento(
            desafio=d, parceiro=parceiro, pendente=d.status == Desafio.Status.PENDENTE,
            para_mim=d.status == Desafio.Status.PENDENTE and d.convidado_id == usuario.id,
            comeca_em=d.inicio if d.inicio and d.inicio > seg else None,
            meus=[x in meus_dias for x in semana] if valendo else [False] * 7,
            dele=[x in dele_dias for x in semana] if valendo else [False] * 7,
            faltam=7 - hoje.weekday(), sequencia=sequencia, semana_passada=passada,
            parceiro_hoje=hoje in dele_dias, eu_hoje=hoje in meus_dias,
            meu_registro=meu_reg, dele_registro=dele_reg)
        if valendo and a.cumprido:
            a.sequencia += 1
        lista.append(a)
    return lista
