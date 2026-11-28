import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import colecoes, servicos
from tracker.models import Entrada, Situacao, Status, TipoColecao, Visibilidade


@pytest.fixture
def ana_com_itens(criar_usuario):
    ana = criar_usuario("ana")
    r1, _ = servicos.adicionar(ana, DOI_TOMLIN, status=Status.CONCLUIDO,
                               visibilidade=Visibilidade.PUBLICO)
    r2, _ = servicos.adicionar(ana, "https://w3.org/owl", titulo="OWL Primer")
    r3, _ = servicos.adicionar(ana, "https://x.org/c", titulo="Curso C",
                               visibilidade=Visibilidade.PUBLICO)
    return ana, [r1, r2, r3]


def test_item_em_varias_colecoes(ana_com_itens):
    ana, (r1, *_) = ana_com_itens
    a = colecoes.criar_colecao(ana, "Web Semântica", TipoColecao.TRILHA)
    b = colecoes.criar_colecao(ana, "Artigo DisSModel", TipoColecao.PROJETO)
    colecoes.adicionar_a_colecao(ana, a.id, r1.id, "base")
    colecoes.adicionar_a_colecao(ana, b.id, r1.id, "trabalhos relacionados")
    assert set(r1.colecoes.values_list("nome", flat=True)) == {"Web Semântica",
                                                               "Artigo DisSModel"}
    notas = sorted(Entrada.objects.filter(registro=r1).values_list("nota", flat=True))
    assert notas == ["base", "trabalhos relacionados"]


def test_adicionar_duas_vezes_nao_duplica(ana_com_itens):
    ana, (r1, *_) = ana_com_itens
    c = colecoes.criar_colecao(ana, "T", TipoColecao.TRILHA)
    colecoes.adicionar_a_colecao(ana, c.id, r1.id)
    colecoes.adicionar_a_colecao(ana, c.id, r1.id)
    assert c.entradas.count() == 1


def test_ordem_e_progresso(ana_com_itens):
    ana, (r1, r2, r3) = ana_com_itens
    c = colecoes.criar_colecao(ana, "T", TipoColecao.TRILHA)
    es = [colecoes.adicionar_a_colecao(ana, c.id, r.id) for r in (r1, r2, r3)]
    colecoes.mover_entrada(ana, es[2].id, -1)
    assert [e.registro_id for e in c.entradas.all()] == [r1.id, r3.id, r2.id]
    colecoes.mover_entrada(ana, es[0].id, -1)  # já é o primeiro: nada muda
    assert [e.registro_id for e in c.entradas.all()] == [r1.id, r3.id, r2.id]
    p = colecoes.progresso(c.entradas.all())
    assert (p.concluidos, p.total, p.percentual) == (1, 3, 33)


def test_nao_adiciona_registro_de_outra_pessoa(ana_com_itens, criar_usuario):
    ana, (r1, *_) = ana_com_itens
    bia = criar_usuario("bia")
    c_bia = colecoes.criar_colecao(bia, "Minha", TipoColecao.TRILHA)
    with pytest.raises(servicos.NaoEncontrado):
        colecoes.adicionar_a_colecao(bia, c_bia.id, r1.id)
    c_ana = colecoes.criar_colecao(ana, "Da Ana", TipoColecao.TRILHA)
    with pytest.raises(servicos.NaoEncontrado):
        colecoes.adicionar_a_colecao(bia, c_ana.id, r1.id)


def test_colecao_privada_e_404_para_outros(client, ana_com_itens, criar_usuario):
    ana, _ = ana_com_itens
    c = colecoes.criar_colecao(ana, "Privada", TipoColecao.TRILHA)
    client.force_login(criar_usuario("bia"))
    assert client.get(reverse("colecao", args=[c.id])).status_code == 404
    assert client.get(reverse("bibtex", args=[c.id])).status_code == 404
    assert client.post(reverse("editar_colecao", args=[c.id]), {"nome": "x"}).status_code == 404
    assert client.post(reverse("excluir_colecao", args=[c.id])).status_code == 404


def test_colecao_publica_esconde_registros_privados(client, ana_com_itens):
    ana, (r1, r2, r3) = ana_com_itens
    c = colecoes.criar_colecao(ana, "Pública", TipoColecao.TRILHA, visibilidade="publico")
    for r in (r1, r2, r3):
        colecoes.adicionar_a_colecao(ana, c.id, r.id, nota=f"nota {r.item.titulo}")
    html = client.get(reverse("colecao", args=[c.id])).content.decode()  # visitante anônimo
    assert "Geographic Information Systems" in html and "Curso C" in html
    assert "OWL Primer" not in html
    assert "OWL Primer" not in colecoes.bibtex(c, None)


def test_outra_pessoa_nao_mexe_nas_entradas(client, ana_com_itens, criar_usuario):
    ana, (r1, *_) = ana_com_itens
    c = colecoes.criar_colecao(ana, "Pública", TipoColecao.TRILHA, visibilidade="publico")
    e = colecoes.adicionar_a_colecao(ana, c.id, r1.id, "original")
    client.force_login(criar_usuario("bia"))
    for nome in ["editar_entrada", "mover_entrada", "remover_entrada"]:
        assert client.post(reverse(nome, args=[e.id]), {f"e{e.id}-nota": "x"}).status_code == 404
    e.refresh_from_db()
    assert e.nota == "original"


def test_bibtex_do_projeto(ana_com_itens):
    ana, (r1, r2, r3) = ana_com_itens
    c = colecoes.criar_colecao(ana, "Artigo", TipoColecao.PROJETO)
    for r in (r1, r2, r3):
        colecoes.adicionar_a_colecao(ana, c.id, r.id)
    descartada = c.entradas.get(registro=r3)
    colecoes.atualizar_entrada(ana, descartada.id, situacao=Situacao.DESCARTADA)
    bib = colecoes.bibtex(c, ana)
    assert "@book{tomlin1990geographic," in bib
    assert "doi = {10.5555/tomlin.1990}" in bib
    assert "OWL Primer" in bib and "Curso C" not in bib


def test_fluxo_web(client, ana_com_itens):
    ana, (r1, *_) = ana_com_itens
    client.force_login(ana)
    r = client.post(reverse("colecoes"), {"nome": "Artigo", "tipo": "projeto",
                                          "visibilidade": "privado", "descricao": ""})
    c = ana.colecoes.get()
    assert r.url == reverse("colecao", args=[c.id])
    client.post(reverse("registro_para_colecao", args=[r1.id]), {"colecao_id": c.id})
    e = c.entradas.get()
    client.post(reverse("editar_entrada", args=[e.id]),
                {f"e{e.id}-situacao": "citada", f"e{e.id}-nota": "seção 2"})
    e.refresh_from_db()
    assert (e.situacao, e.nota) == ("citada", "seção 2")
    bib = client.get(reverse("bibtex", args=[c.id]))
    assert bib["Content-Disposition"].startswith("attachment")
    client.post(reverse("remover_entrada", args=[e.id]))
    assert c.entradas.count() == 0 and ana.registros.filter(id=r1.id).exists()


def test_bibtex_tese_e_dissertacao(criar_usuario):
    ana = criar_usuario("ana")
    t, _ = servicos.adicionar(ana, "https://x.org/t", titulo="Tese T", tipo="tese")
    d, _ = servicos.adicionar(ana, "https://x.org/d", titulo="Dissertação D", tipo="dissertacao")
    c = colecoes.criar_colecao(ana, "Refs", TipoColecao.PROJETO)
    for r in (t, d):
        colecoes.adicionar_a_colecao(ana, c.id, r.id)
    bib = colecoes.bibtex(c, ana)
    assert "@phdthesis{" in bib and "@mastersthesis{" in bib
