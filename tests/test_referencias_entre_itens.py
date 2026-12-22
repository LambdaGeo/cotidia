"""Referências entre itens (ADR 0126): o que um item cita e quem o cita, sem vazar o privado."""

import pytest
from conftest import DOI_TOMLIN
from django.core.management import call_command
from django.urls import reverse

from tracker import citacoes, crossref, servicos
from tracker.models import Item, Referencia, Registro, TipoItem, Visibilidade

DOI_ARTIGO = "10.5555/camara.2008"
DOI_BURROUGH = "10.5555/burrough.1986"
DOI_PRIVADO = "10.5555/so.da.ana"


def _meta(doi, titulo, refs=None, tipo=TipoItem.ARTIGO):
    return crossref.Metadados(titulo=titulo, autores=[("Gilberto", "Câmara")], ano=2008,
                              tipo=tipo, url=f"https://doi.org/{doi}", referencias=refs,
                              onde="Revista", onde_categoria="periodico")


ARTIGO = _meta(DOI_ARTIGO, "Spatial dynamics", [
    crossref.ReferenciaCitada(doi=DOI_TOMLIN, texto="Tomlin (1990). Cartographic Modeling"),
    crossref.ReferenciaCitada(doi=DOI_BURROUGH, texto="Burrough (1986). Principles of GIS"),
    crossref.ReferenciaCitada(texto="Câmara (2000). SPRING, relatório técnico"),
    crossref.ReferenciaCitada(doi=DOI_PRIVADO, texto="Ana (2020). Um artigo que a Ana lê"),
])


@pytest.fixture
def crossref_com_referencias(monkeypatch):
    from conftest import crossref_falso

    metas = {DOI_ARTIGO: ARTIGO,
             DOI_BURROUGH: _meta(DOI_BURROUGH, "Principles of GIS", tipo=TipoItem.LIVRO),
             DOI_PRIVADO: _meta(DOI_PRIVADO, "Artigo só da Ana",
                                [crossref.ReferenciaCitada(doi=DOI_ARTIGO, texto="Câmara 2008")])}
    monkeypatch.setattr(crossref, "buscar_metadados",
                        lambda doi: metas.get(doi) or crossref_falso(doi))
    return metas


# --- Leitura do JSON do Crossref ----------------------------------------------


def test_le_a_lista_do_crossref():
    m = {"reference": [
        {"key": "r1", "DOI": "10.1080/ABC", "unstructured": "Tomlin,  C. D. (1990)\n Cartographic"},
        {"key": "r2", "author": "Burrough", "year": "1986", "volume-title": "Principles of GIS"},
        {"key": "r3"},  # sem nada: some
        "lixo",
    ]}
    refs = crossref.referencias_do_json(m)
    assert [(r.doi, r.texto) for r in refs] == [
        ("10.1080/abc", "Tomlin, C. D. (1990) Cartographic"),
        ("", "Burrough. (1986). Principles of GIS"),
    ]
    assert crossref.referencias_do_json({}) is None  # editora não depositou


# --- Guardar e ligar ----------------------------------------------------------


def test_cadastro_por_doi_guarda_as_referencias_e_liga_o_que_ja_existe(
        criar_usuario, crossref_com_referencias):
    ana = criar_usuario("ana")
    tomlin, _ = servicos.adicionar(ana, DOI_TOMLIN)
    artigo, _ = servicos.adicionar(ana, DOI_ARTIGO)
    refs = list(artigo.item.referencias.all())
    assert len(refs) == 4 and artigo.item.referencias_buscadas_em is not None
    assert refs[0].alvo == tomlin.item  # Tomlin já estava no catálogo
    assert refs[1].alvo is None and refs[1].doi == DOI_BURROUGH
    # Quando alguém cadastra o Burrough, a referência se liga sozinha
    burrough, _ = servicos.adicionar(criar_usuario("bia"), DOI_BURROUGH)
    refs[1].refresh_from_db()
    assert refs[1].alvo == burrough.item
    assert list(burrough.item.citado_por.values_list("item_id", flat=True)) == [artigo.item_id]


def test_buscar_de_novo_troca_a_lista_sem_duplicar(criar_usuario, crossref_com_referencias):
    r, _ = servicos.adicionar(criar_usuario("ana"), DOI_ARTIGO)
    citacoes.guardar_do_crossref(r.item, ARTIGO)
    assert r.item.referencias.count() == 4
    citacoes.guardar_do_crossref(r.item, None)  # Crossref fora do ar: nada muda
    assert r.item.referencias.count() == 4


def test_edicao_com_doi_traz_as_referencias_uma_vez(client, logado, crossref_com_referencias,
                                                    monkeypatch):
    sergio = logado("sergio")
    r, _ = servicos.adicionar(sergio, "", titulo="Spatial dynamics", tipo=TipoItem.ARTIGO)
    url = reverse("editar_item", args=[r.item_id])
    base = {"titulo": "Spatial dynamics", "tipo": "artigo", "onde_categoria": "periodico"}
    resposta = client.post(url, {**base, "doi": DOI_ARTIGO}, follow=True)
    assert "4 referências" in resposta.content.decode()
    assert r.item.referencias.count() == 4
    monkeypatch.setattr(crossref, "buscar_metadados", lambda d: pytest.fail("buscou de novo"))
    client.post(url, {**base, "doi": DOI_ARTIGO, "ano": "2008", "onde": "Revista"})


def test_comando_traz_as_referencias_dos_itens_antigos(criar_usuario, crossref_com_referencias):
    item = Item.objects.create(titulo="Spatial dynamics", doi=DOI_ARTIGO)
    Item.objects.create(titulo="Sem DOI")
    call_command("trazer_referencias", pausa=0)
    item.refresh_from_db()
    assert item.referencias.count() == 4 and item.referencias_buscadas_em is not None
    call_command("trazer_referencias", pausa=0)  # já buscado: não repete
    assert Referencia.objects.count() == 4


# --- Privacidade --------------------------------------------------------------


@pytest.fixture
def cenario(criar_usuario, crossref_com_referencias):
    """Ana tem em privado um artigo que cita o da Bia e que é citado por ele."""
    ana, bia, bob = criar_usuario("ana"), criar_usuario("bia"), criar_usuario("bob")
    privado, _ = servicos.adicionar(ana, DOI_PRIVADO)  # privado por padrão
    artigo, _ = servicos.adicionar(bia, DOI_ARTIGO, visibilidade=Visibilidade.PUBLICO)
    servicos.adicionar(bia, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    return {"ana": ana, "bia": bia, "bob": bob, "artigo": artigo.item, "privado": privado.item}


def test_item_privado_de_outra_pessoa_vira_texto_e_nao_conta(cenario):
    artigo, privado = cenario["artigo"], cenario["privado"]
    assert Referencia.objects.get(item=artigo, doi=DOI_PRIVADO).alvo == privado  # ligado no banco
    para_bob = citacoes.listar(artigo, cenario["bob"])
    assert [linha.item.doi for linha in para_bob.no_cotidia] == [DOI_TOMLIN]
    assert "Ana (2020). Um artigo que a Ana lê" in [linha.texto for linha in para_bob.so_texto]
    assert para_bob.citado_por == []  # o artigo privado da Ana cita este, mas Bob não vê
    assert citacoes.resumo(artigo, cenario["bob"]) == {"total": 4, "no_cotidia": 1,
                                                        "citado_por": 0}
    # A Ana vê o próprio item como ligação, nos dois sentidos
    para_ana = citacoes.listar(artigo, cenario["ana"])
    assert {linha.item.doi for linha in para_ana.no_cotidia} == {DOI_TOMLIN, DOI_PRIVADO}
    assert [linha.item for linha in para_ana.citado_por] == [privado]
    assert citacoes.resumo(artigo, cenario["ana"])["citado_por"] == 1


def test_pagina_de_referencias_para_bob_e_para_visitante(client, cenario):
    url = reverse("referencias", args=[cenario["artigo"].id])
    for entrar in (cenario["bob"], None):
        client.logout()
        if entrar:
            client.force_login(entrar)
        html = client.get(url).content.decode()
        assert "Artigo só da Ana" not in html and f"/item/{cenario['privado'].id}/" not in html
        assert "Citado por" not in html
        assert "@ana" not in html and "@bia" not in html
        assert ("Adicionar" in html) == bool(entrar)  # visitante não cadastra
    # A página de referências do item privado é 404 para quem não o vê
    assert client.get(reverse("referencias", args=[cenario["privado"].id])).status_code in (
        302, 404)


def test_ana_ve_o_proprio_item_na_biblioteca(client, cenario):
    client.force_login(cenario["ana"])
    html = client.get(reverse("referencias", args=[cenario["artigo"].id])).content.decode()
    meu = Registro.objects.get(usuario=cenario["ana"], item=cenario["privado"])
    assert "Artigo só da Ana" in html and "Na biblioteca" in html
    assert reverse("editar_registro", args=[meu.id]) in html
    assert "Citado por" in html


def test_numeros_na_pagina_do_item_e_no_registro(client, cenario):
    artigo = cenario["artigo"]
    client.force_login(cenario["bob"])
    html = client.get(reverse("item", args=[artigo.id])).content.decode()
    assert "4 referências, 1 no Cotidia" in html and "citado por" not in html
    client.force_login(cenario["bia"])
    meu = Registro.objects.get(usuario=cenario["bia"], item=artigo)
    html = client.get(reverse("editar_registro", args=[meu.id])).content.decode()
    assert "4 referências" in html and "Ver as referências" in html


def test_item_sem_referencias_nao_mostra_nada(client, logado):
    r, _ = servicos.adicionar(logado("ana"), DOI_TOMLIN)
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Ver as referências" not in html and 'id="referencias"' not in html
    assert reverse("referencias", args=[r.item_id]) not in html
