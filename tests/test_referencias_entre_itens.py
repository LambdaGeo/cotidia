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
                                                        "citado_por": 0, "pode_ligar": False}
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
    assert "Artigo só da Ana" in html and "Na sua biblioteca" in html
    assert reverse("editar_registro", args=[meu.id]) in html
    assert "Citado por" in html


def test_numeros_na_pagina_do_item_e_no_registro(client, cenario):
    artigo = cenario["artigo"]
    client.force_login(cenario["bob"])
    html = client.get(reverse("item", args=[artigo.id])).content.decode()
    assert "4 referências</a>, 1 dela no Cotidia." in html and "Citado por" not in html
    client.force_login(cenario["bia"])
    meu = Registro.objects.get(usuario=cenario["bia"], item=artigo)
    html = client.get(reverse("editar_registro", args=[meu.id])).content.decode()
    assert "4 referências" in html and "Ver as referências" in html


def test_curso_sem_referencias_nao_mostra_nada(client, logado):
    r, _ = servicos.adicionar(logado("ana"), "", titulo="Curso de Haskell", tipo=TipoItem.CURSO)
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Ver as referências" not in html and 'id="referencias"' not in html
    assert reverse("referencias", args=[r.item_id]) not in html


# --- Ligar à mão (adendo de 22/12) ----------------------------------------------


@pytest.fixture
def biblioteca(criar_usuario):
    ana, bob = criar_usuario("ana"), criar_usuario("bob")
    obra, _ = servicos.adicionar(ana, "", titulo="Minha dissertação", tipo=TipoItem.TESE)
    livro, _ = servicos.adicionar(bob, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    segredo, _ = servicos.adicionar(ana, "", titulo="Rascunho secreto", tipo=TipoItem.ARTIGO)
    return {"ana": ana, "bob": bob, "obra": obra.item, "livro": livro.item,
            "segredo": segredo.item}


def test_quem_tem_o_item_liga_e_so_quem_ligou_desfaz(client, biblioteca):
    ana, bob, obra, livro = (biblioteca[k] for k in ("ana", "bob", "obra", "livro"))
    client.force_login(ana)
    url = reverse("referencias", args=[obra.id])
    html = client.get(url + "?q=cartographic").content.decode()
    assert "Geographic Information Systems" in html and ">Ligar</button>" in html
    client.post(reverse("ligar_referencia", args=[obra.id]), {"alvo_id": livro.id})
    ref = Referencia.objects.get(item=obra)
    assert (ref.alvo, ref.origem, ref.criado_por) == (livro, "manual", ana)
    client.post(reverse("ligar_referencia", args=[obra.id]), {"alvo_id": livro.id})
    assert Referencia.objects.filter(item=obra).count() == 1  # não duplica
    assert "Tirar da lista" in client.get(url).content.decode()
    # O livro agora mostra quem o cita, para quem vê a obra (a Ana)
    assert [linha.item for linha in citacoes.listar(livro, ana).citado_por] == [obra]
    # Bob não tem a obra: não liga, não desfaz
    client.force_login(bob)
    r = client.post(reverse("ligar_referencia", args=[obra.id]), {"alvo_id": livro.id})
    assert r.status_code == 404  # nem vê a obra privada da Ana
    assert client.post(reverse("desfazer_referencia", args=[ref.id])).status_code == 404
    client.force_login(ana)
    client.post(reverse("desfazer_referencia", args=[ref.id]))
    assert not Referencia.objects.filter(item=obra).exists()


def test_nao_liga_item_que_nao_ve_nem_a_si_mesmo(biblioteca, criar_usuario):
    bob, livro = biblioteca["bob"], biblioteca["livro"]
    with pytest.raises(citacoes.NaoPode):
        citacoes.ligar(bob, livro, biblioteca["segredo"].id)  # privado da Ana
    with pytest.raises(citacoes.NaoPode):
        citacoes.ligar(bob, livro, livro.id)
    assert citacoes.candidatos(bob, livro, "Rascunho") == []


def test_ligacao_a_mao_para_item_privado_some_por_inteiro(biblioteca):
    """A Ana liga o livro público ao rascunho dela, privado: o Bob não vê nem o título,
    nem como texto, nem na contagem."""
    ana, bob, livro, segredo = (biblioteca[k] for k in ("ana", "bob", "livro", "segredo"))
    servicos.adicionar(ana, DOI_TOMLIN)  # Ana passa a ter o livro
    citacoes.ligar(ana, livro, segredo.id)
    para_bob = citacoes.listar(livro, bob)
    assert para_bob.total == 0 and para_bob.no_cotidia == [] and para_bob.so_texto == []
    assert citacoes.resumo(livro, bob)["total"] == 0
    assert citacoes.resumo(livro, ana) | {"pode_ligar": None} == {
        "total": 1, "no_cotidia": 1, "citado_por": 0, "pode_ligar": None}


def test_linha_de_referencias_aparece_vazia_em_artigos_para_ligar(client, logado):
    r, _ = servicos.adicionar(logado("ana"), "", titulo="Um artigo", tipo=TipoItem.ARTIGO)
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Ligar uma obra" in html


# --- Cadastrar e ligar (adendo de 22/12) -----------------------------------------


def test_busca_sem_resultado_oferece_cadastrar_com_o_que_foi_digitado(client, biblioteca):
    client.force_login(biblioteca["ana"])
    url = reverse("referencias", args=[biblioteca["obra"].id])
    html = client.get(url + "?q=Relatório da costa norte").content.decode()
    assert "Cadastrar e ligar" in html
    assert 'name="titulo" maxlength="500" value="Relatório da costa norte"' in html
    html = client.get(url + "?q=10.5555/nada").content.decode()
    assert 'name="doi_ou_url" value="10.5555/nada"' in html


def test_cadastrar_e_ligar_cria_o_item_na_biblioteca_e_liga(client, biblioteca):
    ana, obra = biblioteca["ana"], biblioteca["obra"]
    client.force_login(ana)
    r = client.post(reverse("cadastrar_referencia", args=[obra.id]),
                    {"titulo": "Relatório da costa norte", "tipo": "outro",
                     "autores": "Castro, Beatriz", "status": "concluido"}, follow=True)
    assert "Cadastrado e ligado" in r.content.decode()
    novo = Registro.objects.get(usuario=ana, item__titulo="Relatório da costa norte")
    assert novo.status == "concluido" and novo.visibilidade == "privado"
    ref = Referencia.objects.get(item=obra)
    assert (ref.alvo, ref.origem, ref.criado_por) == (novo.item, "manual", ana)
    # Por DOI: título e autores vêm do Crossref; e um DOI já ligado não duplica
    client.post(reverse("cadastrar_referencia", args=[obra.id]), {"doi_ou_url": DOI_TOMLIN})
    client.post(reverse("cadastrar_referencia", args=[obra.id]), {"doi_ou_url": DOI_TOMLIN})
    assert obra.referencias.filter(alvo__doi=DOI_TOMLIN).count() == 1


def test_quem_nao_tem_o_item_nao_cadastra_nada(client, biblioteca):
    bob, livro = biblioteca["bob"], biblioteca["livro"]
    ana = biblioteca["ana"]
    client.force_login(ana)  # Ana vê o livro público do Bob, mas não o tem
    client.post(reverse("cadastrar_referencia", args=[livro.id]), {"titulo": "Obra nova"})
    assert not Item.objects.filter(titulo="Obra nova").exists()
    assert not livro.referencias.exists()
    assert bob  # o livro segue só com o Bob


# --- Rodada 39 de UX (23/12) -------------------------------------------------------


def test_resultado_da_busca_so_diz_na_biblioteca_quando_e(client, biblioteca):
    """O "meu" da página (o registro da obra que cita) não vaza para os resultados."""
    ana, obra = biblioteca["ana"], biblioteca["obra"]
    client.force_login(ana)
    html = client.get(reverse("referencias", args=[obra.id]) + "?q=cartographic").content.decode()
    assert "Geographic Information Systems" in html and ". Na sua biblioteca." not in html


def test_ligar_na_lista_em_texto_abre_o_cadastro_com_o_doi(client, cenario):
    client.force_login(cenario["bia"])
    html = client.get(reverse("referencias", args=[cenario["artigo"].id])).content.decode()
    assert "?q=10." in html and ">Ligar</a>" in html
