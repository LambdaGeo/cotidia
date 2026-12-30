"""Operações privadas do Caderno, compartilhadas por servidor e desktop."""

from django.db import transaction
from django.db.models import Q

from .models import Anotacao, Topico


def listar(usuario, texto="", topico="", registro=None, colecao=None):
    qs = (Anotacao.objects.filter(usuario=usuario)
          .select_related("registro__item", "colecao").prefetch_related("topicos"))
    if texto:
        qs = qs.filter(Q(titulo__icontains=texto) | Q(texto__icontains=texto))
    if topico:
        qs = qs.filter(topicos__nome=topico)
    if registro is not None:
        qs = qs.filter(registro_id=registro)
    if colecao is not None:
        qs = qs.filter(colecao_id=colecao)
    return qs


def nomes_topicos(nomes):
    return list(dict.fromkeys(n.strip().lower() for n in nomes if n.strip()))


def definir_topicos(nota, nomes):
    nota.topicos.set([Topico.objects.get_or_create(nome=n)[0] for n in nomes_topicos(nomes)])


@transaction.atomic
def salvar(form, usuario):
    nota = form.save(commit=False)
    nota.usuario = usuario
    nota.save()
    definir_topicos(nota, form.cleaned_data["topicos_texto"])
    return nota
