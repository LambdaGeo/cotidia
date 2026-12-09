"""Minhas publicações (ADR 0090): obras que a pessoa escreveu, sem registro de estudo."""
import pytest
from conftest import DOI_TOMLIN

from tracker import catalogo, publicacoes, servicos
from tracker.models import Autor, Autoria, Item, Registro


@pytest.fixture
def sergio(criar_usuario):
    u = criar_usuario("sergio")
    u.first_name, u.last_name = "Sérgio Souza", "Costa"
    u.save()
    return u


def _novo(client, **dados):
    base = {"doi_ou_url": "", "titulo": "", "tipo": "", "autores": "",
            "status": ["quero_estudar", "escrevi"], "visibilidade": "privado", "topicos": ""}
    base.update(dados)
    return client.post("/meus/adicionar/", base)


def test_eu_escrevi_cria_a_obra_sem_registro_e_liga_o_autor(client, sergio):
    client.force_login(sergio)
    r = _novo(client, titulo="Programação funcional em Haskell", tipo="livro",
              autores="Costa, Sérgio Souza")
    item = Item.objects.get(titulo="Programação funcional em Haskell")
    assert r.status_code == 302 and r.url == f"/item/{item.id}/"
    assert not Registro.objects.filter(item=item).exists()
    assert publicacoes.meu_autor(sergio).nome_citacao == "Costa, Sérgio Souza"
    assert publicacoes.publicacoes(sergio) == [item]


def test_eu_escrevi_sem_autores_inclui_o_nome_da_conta(client, sergio):
    client.force_login(sergio)
    _novo(client, titulo="Notas de aula")
    item = Item.objects.get(titulo="Notas de aula")
    assert [a.nome_citacao for a in item.lista_autores] == ["Costa, Sérgio Souza"]
    assert publicacoes.meu_autor(sergio) == item.lista_autores[0]


def test_eu_escrevi_por_doi_pergunta_quando_nao_reconhece_o_nome(client, sergio):
    client.force_login(sergio)
    r = _novo(client, doi_ou_url=DOI_TOMLIN)
    item = Item.objects.get(doi=DOI_TOMLIN)
    assert r.url == f"/item/{item.id}/sou-autor/"
    pagina = client.get(r.url).content.decode()
    assert "Qual destes é você?" in pagina and "C. Dana Tomlin" in pagina
    tomlin = item.lista_autores[0]
    client.post(r.url, {"autor": str(tomlin.id)})
    assert publicacoes.meu_autor(sergio) == tomlin


def test_status_continua_valendo_sem_a_caixa(client, sergio):
    client.force_login(sergio)
    _novo(client, titulo="Livro de outra pessoa", status="quero_estudar")
    assert Registro.objects.filter(usuario=sergio, item__titulo="Livro de outra pessoa").exists()
    assert publicacoes.meu_autor(sergio) is None
    assert _novo(client, titulo="X", status="inventado").status_code == 302
    assert not Item.objects.filter(titulo="X").exists()


def test_um_autor_so_pode_ser_de_uma_pessoa(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    autor = catalogo.obter_ou_criar_autor(ana, "Silva, Ana")
    publicacoes.sou_eu(ana, autor.id)
    with pytest.raises(servicos.Invalido):
        publicacoes.sou_eu(bia, autor.id)
    publicacoes.nao_sou_eu(ana)
    assert publicacoes.sou_eu(bia, autor.id) == autor


def test_obra_cadastrada_por_outra_pessoa_aparece_nas_publicacoes(criar_usuario, sergio):
    aluno = criar_usuario("aluno")
    r, _ = servicos.adicionar(aluno, "", titulo="Artigo do professor", tipo="artigo",
                              autores=["Costa, Sérgio Souza"])
    publicacoes.sou_eu(sergio, r.item.lista_autores[0].id)
    assert publicacoes.publicacoes(sergio) == [r.item]
    # o registro do aluno é privado, mas a obra de um autor ligado aparece no catálogo
    leitor = criar_usuario("leitor")
    assert list(catalogo.itens_visiveis(Item.objects.all(), leitor)) == [r.item]
    assert list(catalogo.itens_visiveis(Item.objects.all(), None)) == [r.item]


def test_nao_muda_os_autores_de_obra_alheia(criar_usuario, sergio):
    aluno = criar_usuario("aluno")
    r, _ = servicos.adicionar(aluno, "", titulo="Artigo", tipo="artigo", autores=["Silva, Ana"])
    with pytest.raises(servicos.Invalido):
        publicacoes.marcar_autoria(sergio, r.item.id, None)
    assert [a.nome_citacao for a in r.item.lista_autores] == ["Silva, Ana"]


def test_outra_grafia_do_meu_nome_vira_o_meu_autor_so_nesta_obra(client, sergio):
    client.force_login(sergio)
    _novo(client, titulo="Primeira", autores="Costa, Sérgio Souza")
    _novo(client, titulo="Segunda", autores="Costa, S.\nSilva, Ana")
    segunda = Item.objects.get(titulo="Segunda")
    # "Costa, S." parece comigo, mas eu já sou outro autor: pergunta, com a sugestão marcada
    pagina = client.get(f"/item/{segunda.id}/sou-autor/").content.decode()
    assert "checked" in pagina
    variante = segunda.lista_autores[0]
    client.post(f"/item/{segunda.id}/sou-autor/", {"autor": str(variante.id)})
    meu = publicacoes.meu_autor(sergio)
    assert [a.nome_citacao for a in segunda.lista_autores] == ["Costa, Sérgio Souza", "Silva, Ana"]
    assert {i.titulo for i in publicacoes.publicacoes(sergio)} == {"Primeira", "Segunda"}
    assert Autoria.objects.filter(autor=variante).count() == 0 and meu != variante


def test_autor_da_obra_pode_editar_os_dados(client, sergio):
    client.force_login(sergio)
    _novo(client, titulo="Minha tese", tipo="tese")
    item = Item.objects.get(titulo="Minha tese")
    assert servicos.pode_editar_item(sergio, item)
    assert "Atualizar dados" in client.get(f"/item/{item.id}/").content.decode()


def test_perfil_e_pagina_do_autor_mostram_as_publicacoes(client, criar_usuario, sergio):
    client.force_login(sergio)
    _novo(client, titulo="Programação funcional", tipo="livro")
    autor = publicacoes.meu_autor(sergio)
    visitante = criar_usuario("visitante")
    client.force_login(visitante)
    perfil = client.get("/u/sergio/").content.decode()
    assert "Publicações" in perfil and "Programação funcional" in perfil
    pagina = client.get(f"/autores/{autor.id}/").content.decode()
    assert "No Cotidia" in pagina and "Programação funcional" in pagina
    assert "Sou eu" not in pagina


def test_sou_eu_na_pagina_do_autor_e_desfazer_em_conta(client, criar_usuario):
    ana = criar_usuario("ana")
    autor = Autor.objects.create(nome="Ana", sobrenome="Silva")
    client.force_login(ana)
    assert "Sou eu" in client.get(f"/autores/{autor.id}/").content.decode()
    client.post(f"/autores/{autor.id}/sou-eu/")
    assert publicacoes.meu_autor(ana) == autor
    assert "Este é você" in client.get(f"/autores/{autor.id}/").content.decode()
    assert "Não sou eu" in client.get("/conta/").content.decode()
    client.post("/conta/nao-sou-eu/")
    assert publicacoes.meu_autor(ana) is None


def test_mesclar_autores_leva_a_ligacao(criar_usuario):
    ana = criar_usuario("ana")
    variante = Autor.objects.create(nome="A.", sobrenome="Silva")
    certo = Autor.objects.create(nome="Ana", sobrenome="Silva")
    publicacoes.sou_eu(ana, variante.id)
    catalogo.mesclar_autores(certo, [variante])
    assert publicacoes.meu_autor(ana) == certo
