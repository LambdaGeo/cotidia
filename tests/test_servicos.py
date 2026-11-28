import pytest
from conftest import DOI_TOMLIN

from tracker import servicos
from tracker.models import Item, Status, Visibilidade


def test_item_por_doi_usa_metadados_e_e_reaproveitado(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    r1, _ = servicos.adicionar(ana, f"https://doi.org/{DOI_TOMLIN}")
    r2, _ = servicos.adicionar(bia, DOI_TOMLIN.upper())
    assert r1.item.titulo.startswith("Geographic Information Systems")
    assert r1.item.tipo == "livro"
    assert r1.item_id == r2.item_id
    assert Item.objects.count() == 1


def test_item_por_url_reaproveita_mesma_url(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    servicos.adicionar(ana, "https://curso.org/x", titulo="Curso X")
    servicos.adicionar(bia, "https://curso.org/x", titulo="Outro título")
    assert Item.objects.count() == 1


def test_url_exige_titulo_e_rejeita_javascript(criar_usuario):
    ana = criar_usuario("ana")
    with pytest.raises(servicos.Invalido):
        servicos.adicionar(ana, "https://x.org")
    with pytest.raises(servicos.Invalido):
        servicos.adicionar(ana, "javascript:alert(1)", titulo="x")
    with pytest.raises(servicos.Invalido):
        servicos.adicionar(ana, "   ")  # nem link nem título


def test_item_so_com_titulo(criar_usuario):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Livro impresso da biblioteca", tipo="livro")
    assert (r.item.titulo, r.item.url, r.item.doi) == ("Livro impresso da biblioteca", "", None)


def test_adicionar_duas_vezes_devolve_o_mesmo_registro(criar_usuario):
    ana = criar_usuario("ana")
    r1, criado1 = servicos.adicionar(ana, DOI_TOMLIN)
    r2, criado2 = servicos.adicionar(ana, DOI_TOMLIN)
    assert (criado1, criado2) == (True, False)
    assert r1.id == r2.id


def test_topicos_normalizados_e_filtro(criar_usuario):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN, topicos=["Map Algebra", "GIS", "gis "])
    assert sorted(t.nome for t in r.topicos.all()) == ["gis", "map algebra"]
    assert servicos.meus_registros(ana, topico="GIS").count() == 1
    assert servicos.meus_registros(ana, status=Status.CONCLUIDO).count() == 0


def test_avaliacao_fora_do_intervalo(criar_usuario):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN)
    with pytest.raises(servicos.Invalido):
        servicos.atualizar_registro(ana, r.id, avaliacao=7)


def test_media_ignora_avaliacoes_privadas(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    ra, _ = servicos.adicionar(ana, DOI_TOMLIN)
    rb, _ = servicos.adicionar(bia, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    servicos.atualizar_registro(ana, ra.id, avaliacao=1)
    servicos.atualizar_registro(bia, rb.id, avaliacao=5)
    a = servicos.avaliacoes_publicas(ra.item)
    assert (a.media, a.total) == (5, 1)


def test_token_pessoal(criar_usuario):
    ana = criar_usuario("ana")
    t, valor = servicos.criar_token(ana, "claude")
    assert valor.startswith("at_") and valor not in t.token_hash
    assert servicos.usuario_por_token(valor) == ana
    servicos.revogar_token(ana, t.id)
    assert servicos.usuario_por_token(valor) is None


def test_nao_revoga_token_de_outra_pessoa(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    t, _ = servicos.criar_token(ana, "claude")
    with pytest.raises(servicos.NaoEncontrado):
        servicos.revogar_token(bia, t.id)
