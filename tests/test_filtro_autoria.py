"""Grupo Autoria no filtro da Biblioteca (adendo à ADR 0130): "Minhas publicações" e "Outras
obras" começam marcadas; desmarcar uma mostra só a outra."""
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


def test_sem_filtro_as_duas_marcadas_e_tudo_aparece(client, biblioteca):
    html, vistos = _lista(client, "")
    assert vistos == {"Livro de outro", "Artigo de outro", "Meu artigo"}
    caixas = re.findall(r'<input type="checkbox" name="autoria"[^>]*>', html)
    assert len(caixas) == 2 and all("checked" in c for c in caixas)
    assert "Minhas publicações <span>1</span>" in html
    assert "Outras obras <span>2</span>" in html


def test_so_o_que_nao_e_meu(client, biblioteca):
    html, vistos = _lista(client, "autoria=outras")
    assert vistos == {"Livro de outro", "Artigo de outro"}
    assert '<span class="ativo">Outras obras</span>' in html


def test_so_minhas_publicacoes(client, biblioteca):
    _, vistos = _lista(client, "autoria=minhas")
    assert vistos == {"Meu artigo"}


def test_autoria_soma_com_os_outros_grupos(client, biblioteca):
    _, vistos = _lista(client, "autoria=outras&tipo=artigo")
    assert vistos == {"Artigo de outro"}


def test_nenhuma_autoria_nao_mostra_nada(client, biblioteca):
    _, vistos = _lista(client, "autoria=nenhum")
    assert vistos == set()


def test_painel_com_as_duas_vira_todos(client, biblioteca):
    r = client.get("/meus/?f=1&opcoes_autoria=minhas,outras&autoria=minhas&autoria=outras")
    assert r.status_code == 302 and "autoria" not in r["Location"]


def test_mostrar_conta_a_autoria_sem_expor_ids(client, biblioteca):
    html = client.get("/meus/?f=1").content.decode()
    dados = re.search(r'<script id="universo-filtro" type="application/json">(.*?)</script>',
                      html).group(1)
    linhas = json.loads(dados)
    assert sorted(r[4] for r in linhas) == ["minhas", "outras", "outras"]
    assert all(len(r) == 5 for r in linhas)


def test_sem_publicacao_na_biblioteca_o_grupo_nao_aparece(logado, client):
    logado("ana")
    _novo(client, "Livro qualquer", "livro")
    html = client.get("/meus/?f=1").content.decode()
    assert 'name="autoria"' not in html and "faixa-autoria" not in html
