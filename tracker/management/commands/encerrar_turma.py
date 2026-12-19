"""Apaga as contas da turma no fim do experimento de disciplina (ADR 0120).

Sem --apagar, só mostra quais contas seriam apagadas. A equipe (is_staff) nunca é apagada.
Antes da data de fim do termo (AT_TERMO_FIM), recusa, a não ser com --antes-do-fim."""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from tracker import termo


class Command(BaseCommand):
    help = "Lista (ou apaga, com --apagar) as contas da turma no fim do semestre."

    def add_arguments(self, parser):
        parser.add_argument("--apagar", action="store_true",
                            help="apaga de verdade; sem isto, só lista")
        parser.add_argument("--manter", nargs="*", default=[], metavar="USUARIO",
                            help="contas que ficam, além da equipe")
        parser.add_argument("--antes-do-fim", action="store_true",
                            help="permite apagar antes da data de fim do termo")
        parser.add_argument("--sem-perguntar", action="store_true",
                            help="não pede para digitar APAGAR (para scripts)")

    def handle(self, apagar, manter, antes_do_fim, sem_perguntar, **_):
        contas = list(termo.apagaveis(manter))
        fim = termo.campos()["fim"]
        if not contas:
            self.stdout.write("Nenhuma conta para apagar.")
            return
        self.stdout.write(f"{len(contas)} conta(s) da turma:")
        for u in contas:
            self.stdout.write(f"  {u.username}")
        if not apagar:
            self.stdout.write("Nada foi apagado. Use --apagar para apagar estas contas.")
            return
        hoje = timezone.localdate()
        if not antes_do_fim and (fim is None or hoje <= fim):
            quando = f"o fim é {fim:%d/%m/%Y}" if fim else "AT_TERMO_FIM não está definido"
            raise CommandError(f"Ainda não: {quando}. Use --antes-do-fim para apagar mesmo assim.")
        if not sem_perguntar:
            resposta = input(
                f"Digite APAGAR para apagar {len(contas)} conta(s) com tudo o que é delas: ")
            if resposta.strip() != "APAGAR":
                raise CommandError("Cancelado. Nada foi apagado.")
        with transaction.atomic():
            for u in contas:
                u.delete()  # registros, sessões, cartões, coleções e aceites vão junto (CASCADE)
        dias = settings.BACKUPS_GUARDADOS
        self.stdout.write(self.style.SUCCESS(
            f"{len(contas)} conta(s) apagada(s). "
            f"As cópias de backup antigas saem em até {dias} dias."))
