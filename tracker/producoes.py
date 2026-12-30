"""Sugestões privadas de produção: autoria por nome, sem alterar o catálogo."""

from django.db import transaction
from django.utils import timezone

from .models import EtapaProducao, Perfil, Registro
from .normalizacao import chave_texto
from .servicos import Invalido, perfil_de


def validar_nome(nome: str) -> str:
    nome = nome.strip()
    if len(nome) > 200 or (nome and not chave_texto(nome)):
        raise Invalido("Informe um nome válido de até 200 caracteres.")
    return nome


def definir_nome(usuario, nome: str) -> None:
    p = perfil_de(usuario)
    p.nome_autor_producao = validar_nome(nome)
    p.save(update_fields=["nome_autor_producao"])


def sugeridas(usuario, nome: str, ids=None):
    """Somente registros ativos próprios, ainda não marcados, com nome completo igual."""
    base = Registro.objects.filter(usuario=usuario, arquivado=False, producao=False)
    chave = chave_texto(nome)
    if not chave:
        return base.none()
    if ids is not None:
        base = base.filter(pk__in=ids)
    autores = base.order_by().values_list(
        "pk", "item__autorias__autor__nome", "item__autorias__autor__sobrenome")
    candidatos = {
        pk for pk, prenome, sobrenome in autores.iterator()
        if sobrenome is not None and chave_texto(f"{prenome or ''} {sobrenome}") == chave
    }
    return base.filter(pk__in=candidatos)


@transaction.atomic
def confirmar(usuario, ids: list[int]) -> int:
    """Revalida a seleção no servidor, inclusive o nome atual. Nada muda sem confirmação."""
    p = perfil_de(usuario)
    p = Perfil.objects.select_for_update().get(pk=p.pk)
    qs = sugeridas(usuario, p.nome_autor_producao, ids)
    return qs.update(producao=True, etapa_producao=EtapaProducao.INDEFINIDA,
                     atualizado_em=timezone.now())
