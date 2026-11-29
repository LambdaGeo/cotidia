from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from tracker.backup import backup_banco


class Command(BaseCommand):
    help = "Grava agora uma cópia do banco em AT_BACKUPS (ou na pasta informada)."

    def add_arguments(self, parser):
        parser.add_argument("pasta", nargs="?", default=settings.BACKUPS_DIR)

    def handle(self, pasta, **_):
        if not pasta:
            raise CommandError("informe a pasta ou defina AT_BACKUPS")
        destino = backup_banco(Path(pasta), forcar=True)
        self.stdout.write(f"backup gravado em {destino}")
