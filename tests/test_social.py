from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import servicos
from tracker.models import Registro, Visibilidade


def test_busca_mostra_so_quem_tem_algo_publico(criar_usuario):
    ana, bia, leo = criar_usuario("ana"), criar_usuario("bia"), criar_usuario("leonardo")
    servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    servicos.adicionar(bia, DOI_TOMLIN)  # só privado
    nomes = [p.usuario.username for p in servicos.buscar_pessoas(leo)]
    assert nomes == ["ana"]
    assert [p.usuario.username for p in servicos.buscar_pessoas(leo, "bi")] == []
    # username exato encontra mesmo sem nada público
    assert [p.usuario.username for p in servicos.buscar_pessoas(leo, "@bia")] == ["bia"]
    # a própria pessoa não aparece na lista
    assert servicos.buscar_pessoas(ana) == []


def test_busca_por_nome(criar_usuario):
    ana = criar_usuario("ana")
    ana.first_name, ana.last_name = "Ana", "Lima"
    ana.save()
    servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    assert [p.usuario.username for p in servicos.buscar_pessoas(None, "lima")] == ["ana"]


def test_seguir_pela_pagina_de_pessoas(client, criar_usuario, logado):
    ana = criar_usuario("ana")
    servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    bia = logado("bia")
    html = client.get(reverse("pessoas")).content.decode()
    assert "@ana" in html
    r = client.post(reverse("seguir", args=["ana"]), {"next": reverse("pessoas")})
    assert r.url == reverse("pessoas") and bia.seguindo.count() == 1
    r = client.post(reverse("seguir", args=["ana"]), {"next": "https://malicioso.example/"})
    assert r.url == reverse("perfil", args=["ana"])  # não segue para fora do site


def test_visibilidade_padrao(client, logado):
    ana = logado("ana")
    servicos.atualizar_conta(ana, nome="Ana Lima", bio="GIS", visibilidade_padrao="publico")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN)
    assert r.visibilidade == "publico"
    # quem informa a visibilidade explicitamente continua mandando
    r2, _ = servicos.adicionar(ana, "https://x.org", titulo="X", visibilidade="privado")
    assert r2.visibilidade == "privado"
    # o formulário já vem com a preferência marcada
    html = client.get(reverse("meus_itens")).content.decode()
    assert 'value="publico" selected' in html


def test_conta_e_bio(client, logado):
    ana = logado("ana")
    client.post(reverse("conta"), {"nome": "Ana Lima", "bio": "<b>GIS</b> e ontologias",
                                   "visibilidade_padrao": "publico"})
    ana.refresh_from_db()
    assert ana.get_full_name() == "Ana Lima"
    assert servicos.perfil_de(ana).visibilidade_padrao == "publico"
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "&lt;b&gt;GIS&lt;/b&gt; e ontologias" in html


def test_quero_estudar_respeita_padrao(client, criar_usuario, logado):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN, visibilidade=Visibilidade.PUBLICO)
    bia = logado("bia")
    servicos.atualizar_conta(bia, nome="Bia", bio="", visibilidade_padrao="publico")
    html = client.get(reverse("item", args=[r.item_id])).content.decode()
    assert 'name="visibilidade" value="publico"' in html
    client.post(reverse("adicionar"), {"doi_ou_url": DOI_TOMLIN, "status": "quero_estudar",
                                       "visibilidade": "publico"})
    assert Registro.objects.get(usuario=bia).visibilidade == "publico"
