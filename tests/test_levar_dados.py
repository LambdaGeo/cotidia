"""Biblioteca inteira em BibTeX e RIS e a página Leve seus dados (ADR 0121)."""

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import referencias, servicos
from tracker.models import Status


@pytest.fixture
def ana_com_biblioteca(criar_usuario):
    ana = criar_usuario("ana")
    livro, _ = servicos.adicionar(ana, DOI_TOMLIN, status=Status.CONCLUIDO)
    servicos.definir_topicos(livro, ["SIG", "álgebra de mapas"])
    servicos.adicionar(ana, "https://w3.org/owl", titulo="OWL Primer")
    servicos.adicionar(ana, "https://duolingo.com/ingles", titulo="Inglês", tipo="pratica")
    return ana


def test_bibtex_leva_a_biblioteca_inteira_sem_praticas(ana_com_biblioteca):
    bib = referencias.bibtex(ana_com_biblioteca)
    assert "@book{tomlin1990geographic," in bib
    assert "doi = {10.5555/tomlin.1990}" in bib
    assert "keywords = {sig, álgebra de mapas, cotidia:concluido}" in bib
    assert "OWL Primer" in bib  # fora de qualquer coleção, entra igual
    assert "Inglês" not in bib


def test_ris_tem_um_registro_por_item(ana_com_biblioteca):
    ris = referencias.ris(ana_com_biblioteca)
    blocos = ris.strip().split("\r\n\r\n")
    assert len(blocos) == 2
    tomlin = next(b for b in blocos if "Cartographic" in b)
    linhas = tomlin.split("\r\n")
    assert linhas[0] == "TY  - BOOK" and linhas[-1] == "ER  - "
    assert "AU  - Tomlin, C. Dana" in linhas
    assert "PY  - 1990" in linhas and "DO  - 10.5555/tomlin.1990" in linhas
    assert "KW  - sig" in linhas and "KW  - cotidia:concluido" in linhas


def test_biblioteca_vazia_nao_quebra(criar_usuario):
    ana = criar_usuario("ana")
    assert referencias.bibtex(ana) == "" and referencias.ris(ana) == ""


def test_baixar_pela_tela_exportar(client, ana_com_biblioteca):
    client.force_login(ana_com_biblioteca)
    r = client.get(reverse("exportar"), {"formato": "bibtex"})
    assert r["Content-Type"].startswith("application/x-bibtex")
    assert ".bib" in r["Content-Disposition"] and b"@book{" in r.content
    r = client.get(reverse("exportar"), {"formato": "ris"})
    assert ".ris" in r["Content-Disposition"] and b"TY  - BOOK" in r.content
    html = client.get(reverse("exportar")).content.decode()
    assert 'value="bibtex"' in html and 'value="ris"' in html


def test_so_os_meus_itens(client, ana_com_biblioteca, criar_usuario):
    bia = criar_usuario("bia")
    client.force_login(bia)
    assert b"Cartographic" not in client.get(reverse("exportar"), {"formato": "bibtex"}).content


def test_pagina_leve_seus_dados(client, logado):
    r = client.get(reverse("levar_dados"))  # visitante não tem dados para levar
    assert r.status_code == 302 and r.url.startswith(reverse("entrar"))
    logado("ana")
    html = client.get(reverse("levar_dados")).content.decode()
    for nome in ("cartoes_anki", "exportar_sessoes_csv", "caderno_md"):
        assert reverse(nome) in html
    assert "formato=bibtex" in html and "formato=ris" in html and "formato=json" in html
    assert reverse("levar_dados") in client.get(reverse("conta")).content.decode()
    # Critérios de UX: sem nome de formato no texto e sem cartões (docs/ux).
    conteudo = html[html.index("<main"):html.index("</main>")]
    assert "Markdown" not in conteudo and 'class="cartao' not in conteudo


def test_termo_leva_a_pagina_e_ela_abre_sem_aceite(client, settings, logado):
    settings.RECURSOS = {**settings.RECURSOS, "termo": True}
    settings.TERMO = {"disciplina": "X", "inicio": "2027-02-02", "fim": "2027-03-20",
                      "contato": "a@b.org"}
    assert reverse("levar_dados") in client.get(reverse("termo")).content.decode()
    logado("ana")
    r = client.get(reverse("levar_dados"))
    assert r.status_code == 200 and "20/03/2027" in r.content.decode()
    assert client.get(reverse("exportar"), {"formato": "ris"}).status_code == 200
