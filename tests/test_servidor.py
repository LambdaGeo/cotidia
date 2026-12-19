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
    for _ in range(2):
        assert client.post(url, {"username": "ana", "password": "errada"}).status_code == 200
    # o terceiro erro já mostra o bloqueio, e a senha certa não passa enquanto durar
    assert client.post(url, {"username": "ana", "password": "errada"}).status_code == 429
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


@override_settings(LOGIN_TENTATIVAS=3)
def test_aviso_das_tentativas_que_restam(client, criar_usuario):
    criar_usuario("ana")
    url = reverse("entrar")
    primeira = client.post(url, {"username": "ana", "password": "errada"}).content.decode()
    assert "Restam 2 tentativas" in primeira
    segunda = client.post(url, {"username": "ana", "password": "errada"}).content.decode()
    assert "Mais uma tentativa errada" in segunda
    terceira = client.post(url, {"username": "ana", "password": "errada"})
    assert terceira.status_code == 429 and "pausado até às" in terceira.content.decode()


@override_settings(LOGIN_TENTATIVAS=2, LOGIN_TENTATIVAS_CONTA=3)
def test_conta_bloqueada_mesmo_trocando_de_endereco(client, criar_usuario):
    criar_usuario("ana")
    url = reverse("entrar")
    for ip in ("203.0.113.1", "203.0.113.2", "203.0.113.3"):
        client.post(url, {"username": "ana", "password": "errada"}, REMOTE_ADDR=ip)
    resp = client.post(url, {"username": "ana", "password": SENHA}, REMOTE_ADDR="203.0.113.9")
    assert resp.status_code == 429 and "esta conta" in resp.content.decode()


@override_settings(LOGIN_TENTATIVAS_IP=4)
def test_endereco_bloqueado_ao_testar_muitas_contas(client, criar_usuario):
    criar_usuario("ana")
    url = reverse("entrar")
    for nome in ("a", "b", "c", "d"):
        client.post(url, {"username": nome, "password": "x"}, REMOTE_ADDR="203.0.113.1")
    resp = client.post(url, {"username": "ana", "password": SENHA}, REMOTE_ADDR="203.0.113.1")
    assert resp.status_code == 429 and "desta rede" in resp.content.decode()
    # outro endereço entra normalmente
    ok = client.post(url, {"username": "ana", "password": SENHA}, REMOTE_ADDR="203.0.113.2")
    assert ok.status_code == 302


@override_settings(LOGIN_TENTATIVAS=2)
def test_atras_do_tailscale_cada_aluno_conta_pelo_proprio_ip(client, criar_usuario):
    """O `tailscale serve` conecta pela rede do Docker e põe o IP real no X-Forwarded-For."""
    criar_usuario("ana")
    url = reverse("entrar")
    proxy = {"REMOTE_ADDR": "172.18.0.1"}
    for _ in range(2):
        client.post(url, {"username": "ana", "password": "errada"},
                    HTTP_X_FORWARDED_FOR="198.51.100.7", **proxy)
    bloqueado = client.post(url, {"username": "ana", "password": SENHA},
                            HTTP_X_FORWARDED_FOR="198.51.100.7", **proxy)
    assert bloqueado.status_code == 429
    # a mesma conta, de outro aluno/endereço, ainda entra
    ok = client.post(url, {"username": "ana", "password": SENHA},
                     HTTP_X_FORWARDED_FOR="198.51.100.8", **proxy)
    assert ok.status_code == 302


def test_ip_do_cliente_so_confia_no_proxy(rf):
    from tracker.login import ip_do_cliente

    # quem conecta direto não escolhe o próprio endereço
    direto = rf.get("/", REMOTE_ADDR="203.0.113.5", HTTP_X_FORWARDED_FOR="1.2.3.4")
    assert ip_do_cliente(direto) == "203.0.113.5"
    # atrás do proxy, vale o último endereço não confiável; o resto o cliente pode forjar
    proxy = rf.get("/", REMOTE_ADDR="127.0.0.1",
                   HTTP_X_FORWARDED_FOR="1.2.3.4, 198.51.100.7, 172.18.0.1")
    assert ip_do_cliente(proxy) == "198.51.100.7"
    lixo = rf.get("/", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="nada")
    assert ip_do_cliente(lixo) == "127.0.0.1"


def test_admin_entra_pela_tela_com_limite(client, db):
    resp = client.get("/admin/")
    assert resp.status_code == 302
    seguinte = client.get(resp["Location"])
    assert seguinte.status_code == 302
    assert seguinte["Location"] == reverse("entrar") + "?next=/admin/"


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


def test_limpa_as_sessoes_vencidas(db):
    from django.contrib.sessions.models import Session
    from django.utils import timezone

    from tracker.backup import limpar_sessoes

    agora = timezone.now()
    Session.objects.create(session_key="vencida", session_data="x",
                           expire_date=agora - dt.timedelta(days=1))
    Session.objects.create(session_key="valendo", session_data="x",
                           expire_date=agora + dt.timedelta(days=1))
    limpar_sessoes()
    assert list(Session.objects.values_list("session_key", flat=True)) == ["valendo"]


def test_laco_limpa_as_sessoes_uma_vez_por_dia_mesmo_se_o_backup_falha(monkeypatch, tmp_path):
    import asyncio

    from tracker import backup

    def backup_quebrado(pasta):
        raise OSError("disco cheio")

    limpezas, voltas = [], []

    async def dormir(_segundos):
        voltas.append(1)
        if len(voltas) == 3:
            raise asyncio.CancelledError

    monkeypatch.setattr(backup.settings, "BACKUPS_DIR", str(tmp_path))
    monkeypatch.setattr(backup, "backup_banco", backup_quebrado)
    monkeypatch.setattr(backup, "limpar_sessoes", lambda: limpezas.append(1))
    monkeypatch.setattr(backup.asyncio, "sleep", dormir)
    try:
        asyncio.run(backup.laco_diario())
    except asyncio.CancelledError:
        pass
    assert len(voltas) == 3  # três voltas no mesmo dia
    assert len(limpezas) == 1


# --- Aparelho conhecido (ADR 0123): colega na mesma rede não pausa o login de outro --------


def _entrar_e_sair(client, usuario):
    r = client.post(reverse("entrar"), {"username": usuario, "password": SENHA})
    assert r.status_code == 302
    client.post(reverse("sair"))


@override_settings(LOGIN_TENTATIVAS=3)
def test_colega_na_mesma_rede_nao_pausa_quem_ja_entrou(client, criar_usuario):
    from django.test import Client

    criar_usuario("ana")
    _entrar_e_sair(client, "ana")  # o navegador da Ana fica conhecido
    colega = Client()  # outro navegador, mesmo endereço (a rede da universidade)
    for _ in range(3):
        colega.post(reverse("entrar"), {"username": "ana", "password": "errada"})
    assert colega.post(reverse("entrar"), {"username": "ana", "password": SENHA}).status_code == 429
    assert client.post(reverse("entrar"), {"username": "ana", "password": SENHA}).status_code == 302


@override_settings(LOGIN_TENTATIVAS=3)
def test_aparelho_conhecido_tem_limite_proprio(client, criar_usuario):
    criar_usuario("ana")
    _entrar_e_sair(client, "ana")
    for _ in range(3):
        client.post(reverse("entrar"), {"username": "ana", "password": "errada"})
    assert client.post(reverse("entrar"), {"username": "ana", "password": SENHA}).status_code == 429


@override_settings(LOGIN_TENTATIVAS=3)
def test_cookie_de_aparelho_forjado_nao_vale(client, criar_usuario):
    from tracker.login import COOKIE_APARELHO

    criar_usuario("ana")
    for _ in range(3):
        client.post(reverse("entrar"), {"username": "ana", "password": "errada"})
    client.cookies[COOKIE_APARELHO] = "ana"  # sem assinatura
    assert client.post(reverse("entrar"), {"username": "ana", "password": SENHA}).status_code == 429


def test_criar_senha_pelo_link_ja_marca_o_aparelho(client, criar_usuario):
    from tracker import senha
    from tracker.login import COOKIE_APARELHO

    ana = criar_usuario("ana")
    client.post(reverse("nova_senha"), {"codigo": senha.codigo_para(ana)})
    r = client.post(reverse("nova_senha"), {"senha": "outra-Senha-forte-42"})
    assert r.status_code == 302 and COOKIE_APARELHO in r.cookies


def test_duracao_do_login_configuravel(client, criar_usuario, settings):
    settings.SESSION_COOKIE_AGE = 12 * 3600
    criar_usuario("ana")
    r = client.post(reverse("entrar"), {"username": "ana", "password": SENHA})
    assert r.cookies["sessionid"]["max-age"] == 12 * 3600
