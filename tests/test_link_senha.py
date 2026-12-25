"""Link de redefinição de senha gerado pelo administrador (ADR 0099)."""

import re

import pytest
from conftest import SENHA
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Permission
from django.test import override_settings
from django.urls import reverse

from tracker import senha

NOVA = "outra-Senha-forte-42"


@pytest.fixture
def admin_logado(client, django_user_model):
    chefe = django_user_model.objects.create_superuser("chefe", "c@x.org", SENHA)
    client.force_login(chefe)
    return chefe


def _gerar(client, conta):
    url = reverse("admin:auth_user_link_senha", args=[conta.pk])
    html = client.post(url).content.decode()
    return re.search(r'value="(http[^"]+)"', html).group(1)


def _abrir(client, link):
    """Faz o que o navegador faz: o "#" não vai ao servidor; a página manda o código."""
    caminho, codigo = link.split("#", 1)
    assert caminho.endswith(reverse("nova_senha"))
    return client.post(reverse("nova_senha"), {"codigo": codigo})


def test_admin_gera_link_e_registra_no_historico(client, admin_logado, criar_usuario):
    ana = criar_usuario("ana")
    pagina = client.get(f"/admin/auth/user/{ana.pk}/change/").content.decode()
    assert "Gerar link para criar senha nova" in pagina
    confirmar = client.get(reverse("admin:auth_user_link_senha", args=[ana.pk]))
    assert confirmar.status_code == 200 and "/senha/nova/#" not in confirmar.content.decode()
    link = _gerar(client, ana)
    assert "/senha/nova/#" in link
    codigo = link.split("#", 1)[1]
    entrada = LogEntry.objects.get(object_id=str(ana.pk))
    assert "senha nova" in entrada.get_change_message()
    assert codigo not in entrada.change_message


def test_so_superusuario_gera_link(client, criar_usuario, django_user_model):
    ana = criar_usuario("ana")
    equipe = django_user_model.objects.create_user("eq", password=SENHA, is_staff=True)
    equipe.user_permissions.add(*Permission.objects.filter(codename__in=[
        "view_user", "change_user"]))
    client.force_login(equipe)
    url = reverse("admin:auth_user_link_senha", args=[ana.pk])
    assert client.post(url).status_code == 403
    assert "Gerar link" not in client.get(f"/admin/auth/user/{ana.pk}/change/").content.decode()


def test_link_troca_a_senha_entra_e_vale_uma_vez(client, admin_logado, criar_usuario):
    ana = criar_usuario("ana")
    link = _gerar(client, ana)
    client.logout()
    resp = _abrir(client, link)
    assert resp.status_code == 302 and resp.url == reverse("nova_senha")
    form = client.get(reverse("nova_senha")).content.decode()
    assert "Criar senha nova" in form and "ana" in form
    resp = client.post(reverse("nova_senha"),
                       {"senha": NOVA})
    # conta sem nada na lista: começa pelas boas-vindas
    assert resp.status_code == 302 and resp.url == reverse("boas_vindas")
    ana.refresh_from_db()
    assert ana.check_password(NOVA)
    assert int(client.session["_auth_user_id"]) == ana.pk
    # usado uma vez, o mesmo link não vale mais
    client.logout()
    de_novo = _abrir(client, link)
    assert de_novo.status_code == 400 and "não vale mais" in de_novo.content.decode()


def test_codigo_errado_ou_sem_codigo(client, criar_usuario):
    ana = criar_usuario("ana")
    uid = senha.codigo_para(ana).split(".")[0]
    assert _abrir(client, f"http://x/senha/nova/#{uid}.abc-123").status_code == 400
    assert _abrir(client, "http://x/senha/nova/#lixo").status_code == 400
    # sem código, a página só mostra o "abrindo" (o script lê o "#") e não troca senha nada
    pagina = client.get(reverse("nova_senha")).content.decode()
    assert "Abrindo o link" in pagina
    client.post(reverse("nova_senha"), {"senha": NOVA})
    ana.refresh_from_db()
    assert ana.check_password(SENHA)


def test_link_vence(client, criar_usuario, settings):
    ana = criar_usuario("ana")
    codigo = senha.codigo_para(ana)
    settings.PASSWORD_RESET_TIMEOUT = -1
    assert client.post(reverse("nova_senha"), {"codigo": codigo}).status_code == 400


def test_conta_desativada_nao_usa_link(client, criar_usuario):
    ana = criar_usuario("ana")
    codigo = senha.codigo_para(ana)
    ana.is_active = False
    ana.save()
    assert client.post(reverse("nova_senha"), {"codigo": codigo}).status_code == 400


def test_senha_fraca_e_recusada(client, criar_usuario):
    ana = criar_usuario("ana")
    client.post(reverse("nova_senha"), {"codigo": senha.codigo_para(ana)})
    resp = client.post(reverse("nova_senha"), {"senha": "123"})
    assert resp.status_code == 200
    ana.refresh_from_db()
    assert ana.check_password(SENHA)


@override_settings(LOGIN_TENTATIVAS=2)
def test_redefinir_tira_a_pausa_do_login(client, criar_usuario):
    ana = criar_usuario("ana")
    for _ in range(2):
        client.post(reverse("entrar"), {"username": "ana", "password": "errada"})
    assert client.post(reverse("entrar"),
                       {"username": "ana", "password": SENHA}).status_code == 429
    client.post(reverse("nova_senha"), {"codigo": senha.codigo_para(ana)})
    client.post(reverse("nova_senha"), {"senha": NOVA})
    client.logout()
    assert client.post(reverse("entrar"),
                       {"username": "ana", "password": NOVA}).status_code == 302


def test_mensagem_do_login_fala_do_link(client, db):
    assert "um link para criar uma nova" in client.get(reverse("entrar")).content.decode()
