"""Indicar um item a um amigo (ADR 0111).

A indicação é só "Fulano indicou este item", com "Quero estudar" e "Dispensar". Não há texto
livre, então não há nada para moderar (mesmo motivo da ADR 0105). Quem indica não fica
sabendo se o amigo dispensou ou já tinha o item; só fica sabendo quando ele quer estudar, e o
cartão avisa isso antes (ADR 0112). Só entre amigos mútuos, um mesmo item uma vez para cada
amigo, com limite diário, e a indicação sem resposta some sozinha depois de VALIDADE.
"""

from dataclasses import dataclass
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from .desafios import amigos_mutuos
from .models import Indicacao, Registro, Seguir
from .servicos import Invalido, NaoEncontrado, meu_registro, registrar_item

VALIDADE = timedelta(days=30)
LIMITE_DIA = 20  # indicações por pessoa em 24 horas, contando todos os amigos
NO_INICIO = 3
RETORNO_VALIDADE = timedelta(days=7)  # "Ana quis estudar..." fica no Início por uma semana


def _novas(usuario):
    """Indicações ainda sem resposta, de quem a pessoa ainda segue, dentro da validade.
    Deixar de seguir quem indicou esconde o que veio dele."""
    return (Indicacao.objects
            .filter(para=usuario, estado=Indicacao.Estado.NOVA,
                    criada_em__gte=timezone.now() - VALIDADE,
                    de__in=Seguir.objects.filter(seguidor=usuario).values("seguido_id"))
            .select_related("de", "item"))


def n_novas(usuario) -> int:
    return _novas(usuario).count()


def _retornos(usuario):
    """Indicações minhas que o amigo quis estudar, ainda sem o meu "Ok" (ADR 0112)."""
    return (Indicacao.objects
            .filter(de=usuario, estado=Indicacao.Estado.ACEITA, retorno_visto=False,
                    respondida_em__gte=timezone.now() - RETORNO_VALIDADE)
            .select_related("para", "item").order_by("-respondida_em"))


def retornos(usuario) -> list[Indicacao]:
    return list(_retornos(usuario))


def n_selo(usuario) -> int:
    """O número em Amigos: indicações para responder e retornos ainda não vistos."""
    return n_novas(usuario) + _retornos(usuario).count()


def retorno_visto(usuario, indicacao_id: int) -> None:
    if not _retornos(usuario).filter(id=indicacao_id).update(retorno_visto=True):
        raise NaoEncontrado("retorno não encontrado")


@dataclass
class Opcao:
    """Um amigo na tela de indicar; `indicado_em` vem preenchido se já recebeu o item."""
    usuario: object
    indicado_em: object = None


def opcoes(usuario, registro_id: int) -> tuple[Registro, list[Opcao]]:
    registro = meu_registro(usuario, registro_id)
    ja = dict(Indicacao.objects.filter(de=usuario, item=registro.item)
              .values_list("para_id", "criada_em"))
    return registro, [Opcao(u, ja.get(u.id)) for u in amigos_mutuos(usuario)]


def indicar(usuario, registro_id: int, usernames: list[str]) -> int:
    """Indica o item do registro aos amigos escolhidos. Devolve quantas indicações saíram.
    Quem já recebeu o item é pulado em silêncio; quem não é amigo mútuo, também."""
    registro = meu_registro(usuario, registro_id)
    nomes = {n for n in usernames if n}
    if not nomes:
        raise Invalido("escolha pelo menos um amigo")
    amigos = [u for u in amigos_mutuos(usuario) if u.username in nomes]
    if not amigos:
        raise Invalido("indicações são entre amigos que se seguem nos dois sentidos")
    feitas_hoje = Indicacao.objects.filter(
        de=usuario, criada_em__gte=timezone.now() - timedelta(days=1)).count()
    ja = set(Indicacao.objects.filter(de=usuario, item=registro.item)
             .values_list("para_id", flat=True))
    novos = [u for u in amigos if u.id not in ja]
    if feitas_hoje + len(novos) > LIMITE_DIA:
        raise Invalido(f"o limite é de {LIMITE_DIA} indicações por dia; tente amanhã")
    n = 0
    for u in novos:
        try:
            with transaction.atomic():
                Indicacao.objects.create(de=usuario, para=u, item=registro.item)
            n += 1
        except IntegrityError:  # duas abas ao mesmo tempo: a outra já indicou
            pass
    return n


@dataclass
class Recebida:
    indicacao: Indicacao
    meu: Registro | None  # o item já está na biblioteca de quem recebeu


def recebidas(usuario, limite: int | None = None) -> list[Recebida]:
    qs = _novas(usuario)
    if limite is not None:
        qs = qs[:limite]
    lista = list(qs)
    meus = {r.item_id: r for r in Registro.objects.filter(
        usuario=usuario, item_id__in=[i.item_id for i in lista])}
    return [Recebida(i, meus.get(i.item_id)) for i in lista]


def responder(usuario, indicacao_id: int, quero: bool) -> Registro | None:
    """"Quero estudar" põe o item na biblioteca como Quero estudar (com a visibilidade padrão
    da pessoa); "Dispensar" só tira a indicação da tela. Devolve o registro, se houver."""
    try:
        ind = _novas(usuario).get(id=indicacao_id)
    except Indicacao.DoesNotExist:
        raise NaoEncontrado("indicação não encontrada") from None
    registro = None
    if quero:
        registro, _ = registrar_item(usuario, ind.item_id)
    ind.estado = Indicacao.Estado.ACEITA if quero else Indicacao.Estado.DISPENSADA
    ind.respondida_em = timezone.now()
    ind.save(update_fields=["estado", "respondida_em"])
    return registro
