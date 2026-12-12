"""Revisão das telas para o beta (ADR 0113): conta, telas vazias e ajustes de texto."""

import pytest
from conftest import SENHA
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse

from tracker import colecoes, estudo, servicos
from tracker.forms import RegistroForm
from tracker.models import Registro

User = get_user_model()
NOVA = "outra-senha-bem-longa-456"


# --- Trocar senha ---------------------------------------------------------------


def test_conta_mostra_trocar_senha_e_apagar(client, logado):
    logado("ana")
    html = client.get(reverse("conta")).content.decode()
    assert reverse("trocar_senha") in html and reverse("apagar_conta") in html


def test_trocar_senha_mantem_o_login(client, logado):
    u = logado("ana")
    r = client.post(reverse("trocar_senha"), {"atual": SENHA, "nova": NOVA})
    assert r.url == reverse("conta")
    u.refresh_from_db()
    assert u.check_password(NOVA)
    assert client.get(reverse("conta")).status_code == 200  # continua dentro


def test_trocar_senha_com_a_atual_errada(client, logado):
    u = logado("ana")
    r = client.post(reverse("trocar_senha"), {"atual": "errada", "nova": NOVA})
    assert r.status_code == 200 and "não confere" in r.content.decode()
    u.refresh_from_db()
    assert u.check_password(SENHA)


def test_trocar_senha_segue_as_regras(client, logado):
    u = logado("ana")
    r = client.post(reverse("trocar_senha"), {"atual": SENHA, "nova": "123"})
    assert r.status_code == 200
    u.refresh_from_db()
    assert u.check_password(SENHA)


# --- Apagar conta ---------------------------------------------------------------


def _com_dados(u):
    r, _ = servicos.adicionar(u, "", titulo="RDF Primer")
    estudo.registrar_sessao(u, r.id, 30)
    colecoes.criar_colecao(u, "Trilha")
    return r


def test_apagar_conta_leva_tudo(client, logado, criar_usuario):
    u = logado("ana")
    bia = criar_usuario("bia")
    r = _com_dados(u)
    servicos.adicionar(bia, "", titulo="RDF Primer")  # o item é compartilhado
    html = client.get(reverse("apagar_conta")).content.decode()
    assert "Apagar minha conta" in html and reverse("exportar") in html
    resp = client.post(reverse("apagar_conta"), {"usuario": "@ana", "senha": SENHA})
    assert resp.url == reverse("entrar")
    assert not User.objects.filter(username="ana").exists()
    assert not Registro.objects.filter(pk=r.pk).exists()
    assert Registro.objects.filter(usuario=bia).exists()  # o da outra pessoa fica
    assert client.get(reverse("inicio")).status_code == 302  # saiu


@pytest.mark.parametrize("dados", [{"usuario": "bia", "senha": SENHA},
                                   {"usuario": "ana", "senha": "errada"}])
def test_apagar_conta_pede_usuario_e_senha_certos(client, logado, dados):
    logado("ana")
    r = client.post(reverse("apagar_conta"), dados)
    assert r.status_code == 200
    assert User.objects.filter(username="ana").exists()


def test_quem_administra_nao_apaga_a_conta(client, db):
    admin = User.objects.create_superuser("admin", password=SENHA)
    client.force_login(admin)
    r = client.post(reverse("apagar_conta"), {"usuario": "admin", "senha": SENHA})
    assert r.status_code == 200
    assert User.objects.filter(username="admin").exists()


@override_settings(RECURSOS={"social": False, "cadastro": False, "login": False,
                             "desktop": True})
def test_sem_login_nao_ha_trocar_senha_nem_apagar(client, logado):
    logado("ana")
    assert client.get(reverse("trocar_senha")).status_code == 404
    assert client.get(reverse("apagar_conta")).status_code == 404


# --- Telas vazias ---------------------------------------------------------------


def test_biblioteca_vazia_explica_por_onde_comecar(client, logado):
    logado("ana")
    html = client.get(reverse("meus_itens")).content.decode()
    assert "Sua biblioteca começa aqui" in html
    assert "Comece adicionando um DOI" not in html


def test_progresso_sem_estudo_nao_mostra_grafico_zerado(client, logado):
    u = logado("ana")
    html = client.get(reverse("progresso")).content.decode()
    assert "Últimas 12 semanas" not in html and 'class="vazio"' in html
    r = _com_dados(u)
    assert r
    assert "Últimas 12 semanas" in client.get(reverse("progresso")).content.decode()


def test_perfil_sem_estudo_mostra_uma_frase(client, logado):
    u = logado("ana")
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "Ainda sem estudo registrado" in html and "Últimos 12 meses" not in html
    _com_dados(u)
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "Ainda sem estudo registrado" not in html and "Últimos 12 meses" in html


# --- Ajustes de texto e de caminho -----------------------------------------------


def test_rotulos_sem_dois_pontos(client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, "", titulo="RDF Primer")
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Avaliação</label>" in html and "Avaliação:</label>" not in html


def test_avaliacao_de_1_a_5_mas_guarda_um_0_antigo(logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, "", titulo="RDF Primer")
    valores = [v for v, _ in RegistroForm(instance=r).fields["avaliacao"].choices]
    assert valores == ["", 1, 2, 3, 4, 5]
    Registro.objects.filter(pk=r.pk).update(avaliacao=0)
    r.refresh_from_db()
    assert 0 in [v for v, _ in RegistroForm(instance=r).fields["avaliacao"].choices]


def test_editor_de_notas_sem_a_palavra_markdown(client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, "", titulo="RDF Primer")
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Como formatar" in html and "Markdown: **negrito**" not in html


def test_adicionar_por_get_leva_ao_quadro_de_novo_item(client, logado):
    logado("ana")
    r = client.get(reverse("adicionar"))
    assert r.status_code == 302 and r.url == reverse("meus_itens") + "#novo"


def test_cartoes_vazio_aponta_para_revisar(client, logado):
    logado("ana")
    html = client.get(reverse("cartoes")).content.decode()
    assert "volta em Revisar" in html and "Anki" not in html.split("Novo cartão")[0]
