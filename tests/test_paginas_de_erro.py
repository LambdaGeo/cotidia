"""Páginas de erro em português, no estilo da página Sem conexão (revisão de usabilidade
antes de congelar, 25/12/2026)."""
import pytest
from django.template.loader import get_template
from django.test import Client, override_settings


@override_settings(DEBUG=False)
@pytest.mark.django_db
def test_404_em_portugues_com_volta(client):
    r = client.get("/endereco-que-nao-existe/")
    html = r.content.decode()
    assert r.status_code == 404
    assert "Página não encontrada" in html and "Voltar ao início" in html
    assert "Not Found" not in html


@override_settings(DEBUG=False)
@pytest.mark.django_db
def test_falha_de_csrf_explica_e_volta():
    r = Client(enforce_csrf_checks=True).post("/entrar/", {"username": "a", "password": "b"})
    html = r.content.decode()
    assert r.status_code == 403
    assert "Não deu para salvar" in html and "Voltar ao início" in html
    assert "CSRF" not in html


def test_500_e_403_desenham_sem_contexto():
    assert "Algo deu errado" in get_template("500.html").render({})
    assert "Sem acesso" in get_template("403.html").render({})
