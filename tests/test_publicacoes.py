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


def test_obra_cadastrada_por_outra_pessoa_entra_quando_esta_na_minha_lista(criar_usuario, sergio):
    """Avaliação de segurança de 25/12/2026: a obra de um autor ligado só aparece no catálogo
    se quem se ligou a cadastrou ou a tem na lista. Antes, bastava a ligação, e quem se ligasse
    ao autor de uma obra privada de outra pessoa a tornava visível para todos."""
    aluno = criar_usuario("aluno")
    r, _ = servicos.adicionar(aluno, "", titulo="Artigo do professor", tipo="artigo",
                              autores=["Costa, Sérgio Souza"])
    # Uma ligação feita antes da regra nova (ou pela curadoria): não abre a obra privada.
    publicacoes.sou_eu(sergio, r.item.lista_autores[0].id, conferir=False)
    leitor = criar_usuario("leitor")
    assert publicacoes.publicacoes(sergio, sergio) == []
    assert list(catalogo.itens_visiveis(Item.objects.all(), leitor)) == []
    assert list(catalogo.itens_visiveis(Item.objects.all(), None)) == []
    # Com a obra na lista dele, ela é publicação dele e aparece para todos.
    Registro.objects.create(usuario=sergio, item=r.item)
    assert publicacoes.publicacoes(sergio, leitor) == [r.item]
    assert list(catalogo.itens_visiveis(Item.objects.all(), None)) == [r.item]


def test_sou_eu_nao_serve_para_autor_de_obra_privada_alheia(client, criar_usuario):
    ana, bob = criar_usuario("ana"), criar_usuario("bob")
    r, _ = servicos.adicionar(ana, "", titulo="Rascunho da Ana", tipo="tese",
                              autores=["Souza, Ana"], visibilidade="privado")
    autor = r.item.lista_autores[0]
    with pytest.raises(servicos.NaoEncontrado):
        publicacoes.sou_eu(bob, autor.id)
    client.force_login(bob)
    assert client.get(f"/autores/{autor.id}/").status_code == 404
    assert client.post(f"/autores/{autor.id}/sou-eu/").status_code == 404
    assert publicacoes.meu_autor(bob) is None
    assert client.get(f"/item/{r.item.id}/").status_code == 404
    assert "Rascunho da Ana" not in client.get("/u/bob/").content.decode()
    # A própria Ana continua podendo se ligar ao seu nome.
    assert publicacoes.sou_eu(ana, autor.id) == autor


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


# Autoria à vista na tela do registro (adendo de 24/12/2026 à ADR 0090): o artigo entrou
# pelo DOI com o nome da pessoa entre os autores, mas o "Sou autor" só existia na página
# do item, atrás de "Quem mais estuda".

def _registro_com_autores(usuario, autores, tipo="artigo", titulo="Uso e cobertura da terra"):
    r, _ = servicos.adicionar(usuario, "", titulo=titulo, tipo=tipo, autores=autores,
                              status="concluido")
    return r


def test_aviso_e_voce_quando_um_autor_tem_o_nome_da_conta(client, sergio):
    r = _registro_com_autores(sergio, ["Rocha, Thomas Victor", "Costa, Sérgio Souza"])
    client.force_login(sergio)
    pagina = client.get(f"/meus/{r.id}/").content.decode()
    assert "É você, Sérgio Souza Costa?" in pagina
    assert "Sou um dos autores" in pagina
    autor = r.item.lista_autores[1]
    resp = client.post(f"/item/{r.item.id}/sou-autor/",
                       {"autor": str(autor.id), "next": f"/meus/{r.id}/"})
    assert resp.status_code == 302 and resp.url == f"/meus/{r.id}/"
    assert publicacoes.meu_autor(sergio) == autor
    assert publicacoes.publicacoes(sergio) == [r.item]
    # o registro de estudo continua como estava
    r.refresh_from_db()
    assert r.status == "concluido"
    pagina = client.get(f"/meus/{r.id}/").content.decode()
    assert "É você" not in pagina and "Você é um dos autores" in pagina


def test_nao_sou_eu_esconde_o_aviso_desta_obra(client, sergio):
    r = _registro_com_autores(sergio, ["Costa, Sérgio Souza"])
    outro = _registro_com_autores(sergio, ["Costa, Sérgio Souza"], titulo="Outro artigo")
    client.force_login(sergio)
    resp = client.post(f"/item/{r.item.id}/nao-sou-autor/", {"next": f"/meus/{r.id}/"})
    assert resp.status_code == 302 and resp.url == f"/meus/{r.id}/"
    pagina = client.get(f"/meus/{r.id}/").content.decode()
    assert "É você" not in pagina and "Sou um dos autores" in pagina
    assert publicacoes.meu_autor(sergio) is None
    assert "É você" in client.get(f"/meus/{outro.id}/").content.decode()


def test_sem_aviso_quando_o_nome_nao_bate_mas_o_link_fica(client, sergio):
    r = _registro_com_autores(sergio, ["Tomlin, C. Dana"])
    client.force_login(sergio)
    pagina = client.get(f"/meus/{r.id}/").content.decode()
    assert "É você" not in pagina
    assert f"/item/{r.item.id}/sou-autor/?next=/meus/{r.id}/" in pagina
    escolha = client.get(f"/item/{r.item.id}/sou-autor/?next=/meus/{r.id}/").content.decode()
    assert "Qual destes é você?" in escolha and f'value="/meus/{r.id}/"' in escolha


def test_sem_aviso_quando_o_autor_ja_e_de_outra_pessoa(client, criar_usuario, sergio):
    homonimo = criar_usuario("outro")
    r = _registro_com_autores(sergio, ["Costa, Sérgio Souza"])
    # O homônimo não vê a obra; a ligação dele é de antes (ou de outra obra com esse autor).
    publicacoes.sou_eu(homonimo, r.item.lista_autores[0].id, conferir=False)
    client.force_login(sergio)
    assert "É você" not in client.get(f"/meus/{r.id}/").content.decode()


def test_outra_grafia_quando_ja_tem_autor(client, sergio):
    meu = catalogo.obter_ou_criar_autor(sergio, "Costa, Sérgio Souza")
    publicacoes.sou_eu(sergio, meu.id)
    r = _registro_com_autores(sergio, ["Costa, S."])
    client.force_login(sergio)
    pagina = client.get(f"/meus/{r.id}/").content.decode()
    assert "É você, S. Costa?" in pagina and "esse nome passa a ser o seu" in pagina
    client.post(f"/item/{r.item.id}/sou-autor/",
                {"autor": str(r.item.lista_autores[0].id), "next": f"/meus/{r.id}/"})
    assert Item.objects.get(id=r.item.id).lista_autores == [meu]


def test_pratica_nao_tem_autoria(client, sergio):
    r = _registro_com_autores(sergio, [], tipo="pratica", titulo="Busuu")
    client.force_login(sergio)
    pagina = client.get(f"/meus/{r.id}/").content.decode()
    assert "Sou um dos autores" not in pagina and "É você" not in pagina


def test_next_de_fora_volta_para_o_item(client, sergio):
    r = _registro_com_autores(sergio, ["Costa, Sérgio Souza"])
    client.force_login(sergio)
    resp = client.post(f"/item/{r.item.id}/nao-sou-autor/", {"next": "https://exemplo.com/"})
    assert resp.url == f"/item/{r.item.id}/"
