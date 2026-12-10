"""Banco configurável (ADR 0095): SQLite por padrão, PostgreSQL com AT_BANCO_URL."""

import os
import subprocess  # nosec B404
import sys
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError

from config.settings import _banco
from tracker import colecoes
from tracker.backup import backup_banco, comando_pg_dump
from tracker.models import Colecao

RAIZ = Path(__file__).resolve().parent.parent


def test_sem_url_usa_sqlite():
    assert _banco("")["ENGINE"] == "django.db.backends.sqlite3"


def test_url_do_postgres():
    banco = _banco("postgres://cotidia:s%40nha@db:5433/cotidia")
    assert banco["ENGINE"] == "django.db.backends.postgresql"
    assert (banco["USER"], banco["PASSWORD"], banco["HOST"], banco["PORT"], banco["NAME"]) == (
        "cotidia", "s@nha", "db", "5433", "cotidia")


def test_url_de_outro_banco_e_recusada():
    with pytest.raises(RuntimeError, match="não suportado"):
        _banco("mysql://u:s@h/b")


def test_pg_dump_leva_a_senha_no_ambiente(tmp_path):
    cmd, env = comando_pg_dump({"NAME": "cotidia", "USER": "u", "PASSWORD": "segredo",
                                "HOST": "db", "PORT": "5432"}, tmp_path / "x.dump")
    assert cmd[0] == "pg_dump" and "--format=custom" in cmd and cmd[-1] == "cotidia"
    assert "--host=db" in cmd and "--username=u" in cmd
    assert "segredo" not in " ".join(cmd) and env["PGPASSWORD"] == "segredo"


@pytest.mark.skipif(not settings.POSTGRES, reason="só com AT_BANCO_URL apontando para Postgres")
@pytest.mark.django_db(transaction=True)
def test_backup_do_postgres_com_pg_dump(tmp_path):
    feito = backup_banco(tmp_path)
    assert feito.suffix == ".dump" and feito.read_bytes()[:5] == b"PGDMP"


def _sqlite_com_dados(caminho: Path) -> None:
    """Um academic_tracker.db de verdade, criado como o app cria (migrate num processo)."""
    env = {**os.environ, "AT_BANCO": str(caminho), "AT_BANCO_URL": "", "AT_DEBUG": "1"}
    roteiro = (
        "from django.contrib.auth.models import User; from tracker import colecoes;"
        "u = User.objects.create_user('ana', password='senha-forte-123');"
        "c = colecoes.criar_colecao(u, 'Trilha'); colecoes.criar_secao(u, c.id, 'Parte 1')"
    )
    for args in (["migrate", "-v0"], ["shell", "-c", roteiro]):
        subprocess.run([sys.executable, "manage.py", *args], cwd=RAIZ, env=env,  # noqa: S603
                       check=True, capture_output=True)


@pytest.mark.django_db(transaction=True)
def test_copiar_do_sqlite(tmp_path, client):
    origem = tmp_path / "academic_tracker.db"
    _sqlite_com_dados(origem)
    antes = origem.read_bytes()
    call_command("copiar_do_sqlite", str(origem))
    assert origem.read_bytes() == antes  # a origem é aberta só para leitura
    ana = User.objects.get(username="ana")
    assert Colecao.objects.get(usuario=ana, nome="Trilha").secoes.get().nome == "Parte 1"
    assert client.login(username="ana", password="senha-forte-123")  # a senha vem junto
    # Depois da cópia, criar coisas novas funciona (as sequências de id foram ajustadas).
    colecoes.criar_colecao(ana, "Nova")
    with pytest.raises(CommandError, match="já tem dados"):
        call_command("copiar_do_sqlite", str(origem))


def test_copiar_de_arquivo_que_nao_existe(tmp_path):
    with pytest.raises(CommandError, match="não encontrado"):
        call_command("copiar_do_sqlite", str(tmp_path / "nada.db"))
