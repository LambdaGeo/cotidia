"""Copia tudo de um arquivo SQLite do Cotidia para o banco atual (PostgreSQL; ADR 0095).

    python manage.py copiar_do_sqlite /data/academic_tracker.db

Cria as tabelas no banco de destino, exporta o SQLite com dumpdata (num processo à parte,
com o próprio app apontando para o arquivo, aberto só para leitura), importa com loaddata
e confere, modelo por modelo, se as contagens batem. Senhas vão junto (são hashes) e a
mídia não muda de lugar. Só copia para um banco vazio, para não misturar dados.
"""

from __future__ import annotations

import json
import os
import subprocess  # nosec B404 - roda o próprio manage.py, sem shell
import sys
import tempfile
from collections import Counter
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from tracker import papeis

# Recriados pelo migrate no destino; os demais apontam para eles por chave natural.
FORA = ["contenttypes", "auth.permission"]


def contagens() -> dict[str, int]:
    """Registros por modelo no banco atual, sem os que o migrate recria."""
    total = {}
    for modelo in apps.get_models():
        rotulo = modelo._meta.label_lower
        if modelo._meta.app_label in FORA or rotulo in FORA or not modelo._meta.managed:
            continue
        if n := modelo._default_manager.count():
            total[rotulo] = n
    return total


def _manage(arquivo: Path, *args: str) -> subprocess.CompletedProcess:
    """Roda o manage.py com o banco apontando para o SQLite, só para leitura."""
    env = {
        **os.environ,
        "AT_BANCO_URL": "",
        "AT_BANCO": f"file:{arquivo.resolve()}?mode=ro",
        "AT_MIDIA": tempfile.gettempdir(),  # não usada aqui
    }
    return subprocess.run(  # noqa: S603  # nosec B603
        [sys.executable, str(Path(settings.BASE_DIR) / "manage.py"), *args],
        env=env, capture_output=True, text=True, check=False,
    )


class Command(BaseCommand):
    help = "Copia os dados de um arquivo SQLite do Cotidia para o banco configurado."

    def add_arguments(self, parser):
        parser.add_argument("arquivo", help="o academic_tracker.db de origem")

    def handle(self, arquivo, **opcoes):
        caminho = Path(arquivo)
        if not caminho.is_file():
            raise CommandError(f"arquivo não encontrado: {caminho}")
        if connection.vendor == "sqlite" and (
            Path(str(connection.settings_dict["NAME"])).resolve() == caminho.resolve()
        ):
            raise CommandError("o arquivo de origem é o próprio banco atual")

        if _manage(caminho, "migrate", "--check").returncode != 0:
            raise CommandError(
                "o SQLite não está na mesma versão do app: suba o app uma vez com ele "
                "(ou rode migrate nele) e tente de novo"
            )

        self.stdout.write(f"Criando as tabelas no {connection.vendor}…")
        call_command("migrate", interactive=False, verbosity=0)
        ja_tem = contagens()
        # Os grupos dos papéis (ADR 0096) nascem com o migrate; o loaddata os reaproveita
        # pelo nome.
        if set(Group.objects.values_list("name", flat=True)) <= set(papeis.PERMISSOES):
            ja_tem.pop("auth.group", None)
        if ja_tem:
            lista = ", ".join(f"{r}: {n}" for r, n in sorted(ja_tem.items()))
            raise CommandError(f"o banco de destino já tem dados ({lista}); use um banco vazio")

        with tempfile.TemporaryDirectory() as pasta:
            dados = Path(pasta) / "dados.json"
            self.stdout.write("Exportando do SQLite…")
            feito = _manage(caminho, "dumpdata", "--natural-foreign", "--natural-primary",
                            *(f"--exclude={x}" for x in FORA), f"--output={dados}")
            if feito.returncode != 0:
                raise CommandError(f"dumpdata falhou: {feito.stderr.strip()}")
            with dados.open(encoding="utf-8") as f:
                origem = dict(Counter(o["model"] for o in json.load(f)))
            self.stdout.write("Importando…")
            call_command("loaddata", str(dados), verbosity=0)

        destino = contagens()
        for rotulo in sorted(origem):
            self.stdout.write(f"  {rotulo}: {origem[rotulo]}")
        diferentes = [
            f"{r} {origem.get(r, 0)}≠{destino.get(r, 0)}"
            for r in sorted(set(origem) | set(destino)) if origem.get(r, 0) != destino.get(r, 0)
        ]
        if diferentes:
            raise CommandError("contagens diferentes (origem≠destino): " + ", ".join(diferentes))
        self.stdout.write(self.style.SUCCESS(
            f"Pronto: {sum(origem.values())} registros copiados, contagens iguais."
        ))
