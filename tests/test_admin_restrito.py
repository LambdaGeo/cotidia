"""O /admin com endereço trocado e só de dentro das redes escolhidas (ADR 0117)."""

import importlib

import pytest
from django.test import override_settings
from django.urls import clear_url_caches, reverse

TAILSCALE = ["100.64.0.0/10", "fd7a:115c:a1e0::/48"]


@pytest.fixture
def admin_logado(client, django_user_model):
    u = django_user_model.objects.create_superuser("chefe", password="x" * 12)
    client.force_login(u)
    return client


@override_settings(ADMIN_REDES=TAILSCALE)
def test_fora_das_redes_o_admin_responde_404(admin_logado):
    # atrás do tailscale serve: o proxy local avisa quem é o cliente
    de_fora = admin_logado.get("/admin/", REMOTE_ADDR="127.0.0.1",
                               HTTP_X_FORWARDED_FOR="203.0.113.9")
    assert de_fora.status_code == 404
    assert admin_logado.get("/admin/auth/user/", REMOTE_ADDR="127.0.0.1",
                            HTTP_X_FORWARDED_FOR="203.0.113.9").status_code == 404
    # o cliente não escapa escrevendo um 100.x antes do endereço real
    forjado = admin_logado.get("/admin/", REMOTE_ADDR="127.0.0.1",
                               HTTP_X_FORWARDED_FOR="100.70.1.2, 203.0.113.9")
    assert forjado.status_code == 404
    de_dentro = admin_logado.get("/admin/", REMOTE_ADDR="127.0.0.1",
                                 HTTP_X_FORWARDED_FOR="100.101.102.103")
    assert de_dentro.status_code == 200
    # o resto do app não muda
    assert admin_logado.get(reverse("inicio"), REMOTE_ADDR="127.0.0.1",
                            HTTP_X_FORWARDED_FOR="203.0.113.9").status_code == 200


def test_sem_redes_configuradas_o_admin_abre_de_qualquer_lugar(admin_logado):
    r = admin_logado.get("/admin/", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="203.0.113.9")
    assert r.status_code == 200


@pytest.fixture
def admin_em_outro_caminho(settings):
    import config.urls

    settings.ADMIN_CAMINHO = "gestao-7f3k"
    importlib.reload(config.urls)
    clear_url_caches()
    yield
    settings.ADMIN_CAMINHO = "admin"
    importlib.reload(config.urls)
    clear_url_caches()


@pytest.mark.usefixtures("admin_em_outro_caminho")
def test_admin_em_endereco_trocado(admin_logado, client):
    assert admin_logado.get("/admin/").status_code == 404
    assert admin_logado.get("/gestao-7f3k/").status_code == 200
    assert reverse("admin:index") == "/gestao-7f3k/"
    # o login do admin continua passando pela tela com limite de tentativas (ADR 0098)
    client.logout()
    resp = client.get("/gestao-7f3k/login/")
    assert resp.status_code == 302 and resp["Location"].startswith(reverse("entrar"))
