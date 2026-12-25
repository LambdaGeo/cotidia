"""Botão "Minhas publicações" no filtro da Biblioteca (adendo à ADR 0130), igual ao Produzindo:
ligado (padrão) mostra tudo; desligado esconde as obras de que a pessoa é autora."""
import json
import re

import pytest

from tests.test_filtro_multiplo import _novo
from tracker import publicacoes
from tracker.models import Autor, Autoria, Registro

TITULOS = ("Livro de outro", "Artigo de outro", "Meu artigo")


def _lista(client, query):
    html = client.get(f"/meus/?f=1&{query}").content.decode()
    return html, {t for t in TITULOS if f">{t}<" in html}


@pytest.fixture
def biblioteca(logado, client):
    u = logado("sergio")
    _novo(client, "Livro de outro", "livro")
    _novo(client, "Artigo de outro", "artigo")
    _novo(client, "Meu artigo", "artigo")
    eu = Autor.objects.create(nome="Sérgio", sobrenome="Costa")
    publicacoes.sou_eu(u, eu.id)
    meu = Registro.objects.get(usuario=u, item__titulo="Meu artigo").item
    Autoria.objects.create(item=meu, autor=eu, ordem=0)
    client.get("/meus/?f=1")
    return u


def test_ligado_mostra_tudo(client, biblioteca):
    html, vistos = _lista(client, "")
    assert vistos == {"Livro de outro", "Artigo de outro", "Meu artigo"}
    chave = re.search(r'<input type="checkbox" role="switch" name="minhas"[^>]*>', html).group(0)
    assert "checked" in chave
    assert 'class="chave-producao chave-minhas" role="switch" aria-checked="true"' in html
    assert "Minhas publicações <span class=\"n\">1</span>" in html


def test_desligado_esconde_as_minhas(client, biblioteca):
    html, vistos = _lista(client, "minhas=0")
    assert vistos == {"Livro de outro", "Artigo de outro"}
    assert '<span class="ativo">Publicações ocultas</span>' in html
    assert 'aria-checked="false"' in html


def test_desligado_soma_com_os_outros_grupos(client, biblioteca):
    _, vistos = _lista(client, "minhas=0&tipo=artigo")
    assert vistos == {"Artigo de outro"}


def test_painel_ligado_manda_o_ultimo_valor(client, biblioteca):
    _, vistos = _lista(client, "minhas=0&minhas=")
    assert vistos == {"Livro de outro", "Artigo de outro", "Meu artigo"}


def test_mostrar_conta_a_autoria_sem_expor_ids(client, biblioteca):
    html = client.get("/meus/?f=1").content.decode()
    dados = re.search(r'<script id="universo-filtro" type="application/json">(.*?)</script>',
                      html).group(1)
    linhas = json.loads(dados)
    assert sorted(r[4] for r in linhas) == ["minhas", "outras", "outras"]
    assert all(len(r) == 5 for r in linhas)


def test_sem_publicacao_na_biblioteca_o_botao_nao_aparece(logado, client):
    logado("ana")
    _novo(client, "Livro qualquer", "livro")
    html = client.get("/meus/?f=1").content.decode()
    assert 'name="minhas"' not in html and "chave-minhas" not in html
