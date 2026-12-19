"""AT_VITRINE=0 fecha a vitrine do catálogo para quem não entrou (ADR 0122)."""

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import colecoes, servicos
from tracker.models import Veiculo


@pytest.fixture
def paginas(criar_usuario):
    ana = criar_usuario("ana")
    reg, _ = servicos.adicionar(ana, DOI_TOMLIN, visibilidade="publico")
    col = colecoes.criar_colecao(ana, "Pública", visibilidade="publico")
    colecoes.adicionar_a_colecao(ana, col.id, reg.id)
    veiculo = Veiculo.objects.create(nome="Revista X")
    autor = reg.item.lista_autores[0]
    return [reverse("item", args=[reg.item_id]), reverse("autor", args=[autor.id]),
            reverse("veiculo", args=[veiculo.id]), reverse("colecao", args=[col.id]),
            reverse("bibtex", args=[col.id]), reverse("markdown_colecao", args=[col.id])]


def test_aberta_por_padrao(client, paginas):
    for url in paginas:
        assert client.get(url).status_code == 200, url


def test_fechada_pede_login_e_volta(client, settings, paginas):
    settings.RECURSOS = {**settings.RECURSOS, "vitrine": False}
    for url in paginas:
        r = client.get(url)
        assert r.status_code == 302, url
        assert r.url.startswith(reverse("entrar")) and "next=" in r.url, url


def test_fechada_continua_para_quem_entrou(client, settings, paginas, logado):
    settings.RECURSOS = {**settings.RECURSOS, "vitrine": False}
    logado("bia")
    for url in paginas:
        assert client.get(url).status_code == 200, url
