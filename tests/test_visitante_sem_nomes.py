"""Visitante não vê quem registrou nem quem montou (ADR 0119); com login, como antes."""

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import colecoes, publicacoes, servicos
from tracker.models import Autor, Visibilidade


@pytest.fixture
def cenario(criar_usuario):
    ana, bia, caio = criar_usuario("ana"), criar_usuario("bia"), criar_usuario("caio")
    ra, _ = servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    servicos.adicionar(bia, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    autor = Autor.objects.get(autorias__item=ra.item)
    publicacoes.sou_eu(bia, autor.id)
    c = colecoes.criar_colecao(ana, "Leituras", visibilidade=Visibilidade.PUBLICO)
    colecoes.adicionar_a_colecao(ana, c.id, ra.id)
    return {"item": ra.item, "autor": autor, "colecao": c, "caio": caio}


def _paginas(cenario):
    return [
        reverse("item", args=[cenario["item"].id]),
        reverse("colecao", args=[cenario["colecao"].id]),
        reverse("autor", args=[cenario["autor"].id]),
        reverse("markdown_colecao", args=[cenario["colecao"].id]),
    ]


def test_visitante_nao_ve_nomes_nas_paginas_abertas(client, cenario):
    for url in _paginas(cenario):
        r = client.get(url)
        assert r.status_code == 200, url
        html = r.content.decode()
        for nome in ("@ana", "@bia", "/u/ana/", "/u/bia/", "Bia"):
            assert nome not in html, (url, nome)


def test_visitante_ve_quantos_registraram(client, cenario):
    r = client.get(reverse("item", args=[cenario["item"].id]))
    html = r.content.decode()
    assert "pessoas registraram esta obra" in html
    assert ">2<" in html
    assert "Entre</a> para ver quem" in html


def test_com_login_os_nomes_continuam(client, cenario):
    client.force_login(cenario["caio"])
    item = client.get(reverse("item", args=[cenario["item"].id])).content.decode()
    assert "@ana" in item and "@bia" in item
    assert "Entre</a> para ver quem" not in item
    colecao = client.get(reverse("colecao", args=[cenario["colecao"].id])).content.decode()
    assert "De <a href=\"/u/ana/\">@ana</a>" in colecao
    autor = client.get(reverse("autor", args=[cenario["autor"].id])).content.decode()
    assert "No Cotidia:" in autor and "/u/bia/" in autor
    md = client.get(reverse("markdown_colecao", args=[cenario["colecao"].id])).content.decode()
    assert "@ana" in md
