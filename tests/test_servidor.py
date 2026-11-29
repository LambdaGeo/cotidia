"""Servidor só para você ou um grupo: cadastro fechado, limite de login e backup."""

import datetime as dt
import sqlite3

from conftest import SENHA
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from tracker.backup import backup_banco

SEM_CADASTRO = {"social": True, "cadastro": False, "login": True, "desktop": False}


@override_settings(RECURSOS=SEM_CADASTRO)
def test_cadastro_fechado(client, db):
    assert client.get(reverse("cadastro")).status_code == 404
    html = client.get(reverse("entrar")).content.decode()
    assert "Criar conta" not in html


def test_cadastro_aberto_por_padrao(client, db):
    assert client.get(reverse("cadastro")).status_code == 200
    assert "Criar conta" in client.get(reverse("entrar")).content.decode()


@override_settings(LOGIN_TENTATIVAS=3)
def test_limite_de_tentativas_de_login(client, criar_usuario):
    criar_usuario("ana")
    criar_usuario("bia")
    url = reverse("entrar")
    for _ in range(3):
        assert client.post(url, {"username": "ana", "password": "errada"}).status_code == 200
    bloqueado = client.post(url, {"username": "ana", "password": SENHA})
    assert bloqueado.status_code == 429 and "Muitas tentativas" in bloqueado.content.decode()
    # outra conta não é afetada pelo bloqueio da primeira
    assert client.post(url, {"username": "bia", "password": SENHA}).status_code == 302


@override_settings(LOGIN_TENTATIVAS=3)
def test_acerto_zera_a_contagem(client, criar_usuario):
    criar_usuario("ana")
    url = reverse("entrar")
    for _ in range(2):
        client.post(url, {"username": "ana", "password": "errada"})
    assert client.post(url, {"username": "ana", "password": SENHA}).status_code == 302
    client.logout()
    for _ in range(2):
        client.post(url, {"username": "ana", "password": "errada"})
    assert client.post(url, {"username": "ana", "password": SENHA}).status_code == 302


def _banco(caminho):
    con = sqlite3.connect(caminho)
    con.execute("create table t (v)")
    con.execute("insert into t values ('dados')")
    con.commit()
    con.close()


def test_backup_diario_do_banco(tmp_path):
    origem = tmp_path / "app.db"
    _banco(origem)
    pasta = tmp_path / "backups"
    hoje = dt.date(2026, 11, 29)
    feito = backup_banco(pasta, hoje, origem=origem)
    assert feito.name == "academic_tracker-2026-11-29.db"
    assert sqlite3.connect(feito).execute("select v from t").fetchone() == ("dados",)
    assert backup_banco(pasta, hoje, origem=origem) is None  # um por dia
    for n in range(1, 10):
        backup_banco(pasta, hoje - dt.timedelta(days=n), guardar=5, origem=origem)
    assert len(list(pasta.glob("*.db"))) == 5


def test_comando_backup(tmp_path, monkeypatch):
    from functools import partial

    from tracker.management.commands import backup as comando

    origem = tmp_path / "app.db"
    _banco(origem)
    monkeypatch.setattr(comando, "backup_banco", partial(backup_banco, origem=origem))
    call_command("backup", str(tmp_path / "b"))
    assert list((tmp_path / "b").glob("academic_tracker-*.db"))
