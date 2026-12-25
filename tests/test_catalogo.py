"""Autores e veículos como tabelas compartilhadas (ADR 0021)."""

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import catalogo, colecoes, crossref, servicos
from tracker.models import Autor, Registro, TipoItem, Veiculo
from tracker.normalizacao import chave_autor, chave_texto, separar_nome


def test_normalizacao():
    assert chave_texto("YouTube") == chave_texto("Youtube") == chave_texto("youtube")
    assert separar_nome("Câmara, Gilberto") == ("Gilberto", "Câmara")
    assert separar_nome("Gilberto Câmara") == ("Gilberto", "Câmara")
    assert chave_autor(*separar_nome("Gilberto Câmara")) == chave_autor("Gilberto", "Camara")


def test_mesmo_autor_e_veiculo_escritos_diferente_sao_reaproveitados(criar_usuario):
    u = criar_usuario("ana")
    a1 = catalogo.obter_ou_criar_autor(u, "Câmara, Gilberto")
    a2 = catalogo.obter_ou_criar_autor(u, "Gilberto Camara")
    assert a1.id == a2.id and Autor.objects.count() == 1
    v1 = catalogo.obter_ou_criar_veiculo(u, "YouTube", "plataforma")
    v2 = catalogo.obter_ou_criar_veiculo(u, "Youtube", "plataforma")
    assert v1.id == v2.id and Veiculo.objects.count() == 1


def test_autores_em_ordem_sem_repetir(criar_usuario):
    u = criar_usuario("ana")
    r, _ = servicos.adicionar(u, "", titulo="Livro", autores=[
        "Costa, Sérgio Souza", "Câmara, Gilberto", "Sérgio Souza Costa"])
    assert [a.nome_citacao for a in r.item.lista_autores] == [
        "Costa, Sérgio Souza", "Câmara, Gilberto"]


def test_autores_de_texto():
    assert catalogo.autores_de_texto("Câmara, Gilberto\nCosta, Sérgio") == [
        "Câmara, Gilberto", "Costa, Sérgio"]
    assert catalogo.autores_de_texto("Câmara, Gilberto; Costa, Sérgio") == [
        "Câmara, Gilberto", "Costa, Sérgio"]


def test_crossref_preenche_periodico_editora_e_detalhes(criar_usuario, monkeypatch):
    def falso(doi):
        return crossref.Metadados(
            titulo="Spatial dynamics", autores=[("Gilberto", "Câmara"), ("Ana", "Lima")],
            ano=2020, tipo=TipoItem.ARTIGO, url="https://doi.org/10.1/x",
            onde="Computers & Geosciences", onde_categoria="periodico", editora="Elsevier",
            volume="140", numero="3", paginas="101-120")
    monkeypatch.setattr(crossref, "buscar_metadados", falso)
    u = criar_usuario("ana")
    r, _ = servicos.adicionar(u, "10.1/x")
    i = r.item
    assert (i.onde.nome, i.onde.categoria, i.editora.nome) == (
        "Computers & Geosciences", "periodico", "Elsevier")
    assert (i.volume, i.numero, i.paginas) == ("140", "3", "101-120")
    assert [a.nome_citacao for a in i.lista_autores] == ["Câmara, Gilberto", "Lima, Ana"]


def test_link_detecta_plataforma_e_youtube_traz_titulo_e_canal(criar_usuario):
    u = criar_usuario("ana")
    r, _ = servicos.adicionar(u, "https://www.coursera.org/learn/ml", titulo="Machine Learning",
                              tipo="curso")
    assert r.item.onde.nome == "Coursera" and r.item.onde.categoria == "plataforma"
    v, _ = servicos.adicionar(u, "https://youtu.be/abc123")
    assert v.item.titulo == "Aula de RDF" and v.item.tipo == "video"
    assert v.item.onde.nome == "YouTube"
    assert v.item.autores == "Canal LambdaGeo"


def test_bibtex_completo(criar_usuario):
    u = criar_usuario("ana")
    art, _ = servicos.adicionar(u, "", titulo="Spatial dynamics", tipo="artigo",
                                autores=["Câmara, Gilberto", "Costa, Sérgio Souza"])
    servicos.editar_item(u, art.item_id, titulo="Spatial dynamics", tipo="artigo",
                         ano=2020, onde="Computers & Geosciences", volume="140",
                         paginas="101-120")
    tese, _ = servicos.adicionar(u, "", titulo="Map algebra", tipo="tese",
                                 autores=["Costa, Sérgio Souza"])
    servicos.editar_item(u, tese.item_id, titulo="Map algebra", tipo="tese",
                         onde="INPE")
    evento, _ = servicos.adicionar(u, "", titulo="DisSModel", tipo="artigo",
                                   autores=["Costa, Sérgio Souza"])
    servicos.editar_item(u, evento.item_id, titulo="DisSModel", tipo="artigo",
                         onde="GeoInfo", onde_categoria="evento",
                         titulo_obra="Anais do GeoInfo 2025")
    c = colecoes.criar_colecao(u, "Artigo")
    for r in (art, tese, evento):
        colecoes.adicionar_a_colecao(u, c.id, r.id)
    bib = colecoes.bibtex(c, u)
    assert "author = {Câmara, Gilberto and Costa, Sérgio Souza}" in bib
    assert "journal = {Computers & Geosciences}" in bib
    assert "pages = {101--120}" in bib
    assert "@phdthesis{" in bib and "school = {INPE}" in bib
    assert "@inproceedings{" in bib and "booktitle = {Anais do GeoInfo 2025}" in bib


def test_editar_autores_pelo_formulario(client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, "", titulo="Curso de RDF", tipo="curso")
    client.post(reverse("editar_item", args=[r.item_id]), {
        "titulo": "Curso de RDF", "tipo": "curso", "autores": "Lima, Ana\nCosta, Sérgio",
        "onde": "Youtube", "onde_categoria": "plataforma"})
    catalogo.obter_ou_criar_veiculo(u, "YouTube", "plataforma")
    r.item.refresh_from_db()
    assert r.item.autores == "Ana Lima, Sérgio Costa"
    assert Veiculo.objects.filter(chave="youtube").count() == 1


def test_sugestoes(client, logado):
    u = logado("ana")
    servicos.adicionar(u, "", titulo="X", autores=["Câmara, Gilberto"])
    catalogo.obter_ou_criar_veiculo(u, "YouTube", "plataforma")
    d = client.get(reverse("sugestoes", args=["autores"]) + "?q=camara").json()
    assert d["sugestoes"][0]["nome"] == "Câmara, Gilberto"
    d = client.get(reverse("sugestoes", args=["veiculos"]) + "?q=you").json()
    assert d["sugestoes"][0]["nome"] == "YouTube"
    assert client.get(reverse("sugestoes", args=["usuarios"]) + "?q=a").status_code == 404


def test_sugestoes_exigem_login(client, db):
    assert client.get(reverse("sugestoes", args=["autores"]) + "?q=ca").status_code == 302


def test_pagina_de_autor_nao_revela_itens_so_privados(client, criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    servicos.adicionar(ana, "", titulo="Artigo público", visibilidade="publico",
                       autores=["Câmara, Gilberto"])
    servicos.adicionar(ana, "", titulo="Leitura secreta", visibilidade="privado",
                       autores=["Câmara, Gilberto"])
    autor = Autor.objects.get()
    client.force_login(bia)
    html = client.get(reverse("autor", args=[autor.id])).content.decode()
    assert "Artigo público" in html and "Leitura secreta" not in html
    client.force_login(ana)
    html = client.get(reverse("autor", args=[autor.id])).content.decode()
    assert "Leitura secreta" in html  # a dona vê os próprios


def test_mesclar(criar_usuario):
    u = criar_usuario("ana")
    r, _ = servicos.adicionar(u, "", titulo="X", autores=["Tomlin, Dana"])
    outro = catalogo.obter_ou_criar_autor(u, "Tomlin, C. Dana")
    r2, _ = servicos.adicionar(u, "", titulo="Y", autores=["Tomlin, C. Dana"])
    principal = Autor.objects.get(nome="Dana")
    catalogo.mesclar_autores(principal, [outro])
    assert Autor.objects.count() == 1
    assert r2.item.lista_autores[0].id == principal.id


@pytest.mark.parametrize("url,esperado", [
    ("https://www.youtube.com/watch?v=x", "YouTube"), ("https://youtu.be/x", "YouTube"),
    ("https://www.udemy.com/course/x", "Udemy"), ("https://github.com/a/b", "GitHub"),
    ("https://arxiv.org/abs/1", "arXiv"), ("https://exemplo.org", None),
    ("https://youtube.com.malicioso.example/x", None),
])
def test_detectar_plataforma(url, esperado):
    assert catalogo.detectar_plataforma(url) == esperado




def test_item_do_crossref_tem_autor_como_entidade(criar_usuario):
    u = criar_usuario("ana")
    r, _ = servicos.adicionar(u, DOI_TOMLIN)
    assert r.item.lista_autores[0].sobrenome == "Tomlin"


# --- Página do autor e do veículo (ADR 0088) ---------------------------------


def _autor_com_itens(criar_usuario):
    ana, bia, caio = criar_usuario("ana"), criar_usuario("bia"), criar_usuario("caio")
    meu, _ = servicos.adicionar(ana, "", titulo="Meu livro", visibilidade="privado",
                                autores=["Câmara, Gilberto", "Costa, Sérgio"])
    deles, _ = servicos.adicionar(bia, "", titulo="Livro da Bia", visibilidade="publico",
                                  autores=["Câmara, Gilberto"])
    deles.avaliacao = 4
    deles.save()
    # Um registro privado do mesmo item não entra em nenhum número.
    Registro.objects.create(usuario=caio, item=deles.item, visibilidade="privado", avaliacao=1)
    return ana, bia, Autor.objects.get(sobrenome="Câmara"), meu, deles


def test_autor_separa_os_meus_do_catalogo(client, criar_usuario):
    ana, _, autor, meu, deles = _autor_com_itens(criar_usuario)
    client.force_login(ana)
    v = client.get(reverse("autor", args=[autor.id])).context["v"]
    assert [r.id for r in v.meus] == [meu.id]
    assert [i.id for i in v.outros] == [deles.item.id]  # o meu não se repete no catálogo
    assert v.total == 2


def test_autor_conta_so_registros_publicos(client, criar_usuario):
    ana, _, autor, _, deles = _autor_com_itens(criar_usuario)
    client.force_login(ana)
    resposta = client.get(reverse("autor", args=[autor.id]))
    item = resposta.context["v"].outros[0]
    assert (item.pessoas, item.media, item.avaliacoes) == (1, 4, 1)
    html = resposta.content.decode()
    assert "Na sua biblioteca" in html and "Escreveu com" in html and "Sérgio Costa" in html


def test_autor_para_visitante_mostra_so_o_publico(client, criar_usuario):
    _, _, autor, _, _ = _autor_com_itens(criar_usuario)
    resposta = client.get(reverse("autor", args=[autor.id]))
    v = resposta.context["v"]
    assert v.meus == [] and [i.titulo for i in v.outros] == ["Livro da Bia"]
    assert "Meu livro" not in resposta.content.decode()
    # o coautor só aparece em item privado: não pode ser revelado
    assert v.coautores == []


def test_autor_sem_itens_visiveis(client, criar_usuario):
    ana = criar_usuario("ana")
    servicos.adicionar(ana, "", titulo="Segredo", visibilidade="privado", autores=["Lima, Rui"])
    autor = Autor.objects.get()
    # Avaliação de segurança de 25/12/2026: autor só de obras privadas é "não encontrado",
    # para o nome não vazar.
    resposta = client.get(reverse("autor", args=[autor.id]))
    assert resposta.status_code == 404 and "Segredo" not in resposta.content.decode()


def test_nome_do_autor_e_link_no_meu_item(client, criar_usuario):
    ana, _, autor, meu, _ = _autor_com_itens(criar_usuario)
    client.force_login(ana)
    html = client.get(reverse("editar_registro", args=[meu.id])).content.decode()
    assert f'href="{reverse("autor", args=[autor.id])}"' in html


def test_pagina_de_veiculo_usa_a_vitrine(client, criar_usuario):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, "https://www.youtube.com/watch?v=abc", visibilidade="publico")
    client.force_login(ana)
    resposta = client.get(reverse("veiculo", args=[r.item.onde.id]))
    assert [x.id for x in resposta.context["v"].meus] == [r.id]
