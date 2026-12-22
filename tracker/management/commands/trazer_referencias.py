"""Busca no Crossref a lista de referências dos itens com DOI que ainda não a têm (ADR 0126).

Itens cadastrados antes das referências existirem só ganham a lista quando alguém edita os
dados. Este comando faz isso de uma vez, um item por segundo, para não pesar no Crossref.
Só preenche referências: os outros dados do item ficam como estão."""

import time

from django.core.management.base import BaseCommand

from tracker import citacoes, crossref
from tracker.models import Item


class Command(BaseCommand):
    help = "Traz do Crossref as referências dos itens com DOI que ainda não foram buscados."

    def add_arguments(self, parser):
        parser.add_argument("--limite", type=int, default=200,
                            help="quantos itens no máximo nesta rodada (padrão 200)")
        parser.add_argument("--pausa", type=float, default=1.0,
                            help="segundos entre uma busca e outra (padrão 1)")

    def handle(self, limite, pausa, **_):
        itens = list(Item.objects.filter(doi__isnull=False, referencias_buscadas_em=None)
                     .order_by("id")[:limite])
        com_lista = sem_resposta = 0
        for n, item in enumerate(itens):
            if n and pausa:
                time.sleep(pausa)
            meta = crossref.buscar_metadados(item.doi)
            if meta is None:
                sem_resposta += 1
                continue
            citacoes.guardar_do_crossref(item, meta)
            if meta.referencias:
                com_lista += 1
        self.stdout.write(
            f"{len(itens)} item(ns) com DOI buscado(s): {com_lista} com referências, "
            f"{sem_resposta} sem resposta do Crossref (ficam para a próxima rodada).")
