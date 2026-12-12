from conftest import DOI_TOMLIN, SENHA
from django.urls import reverse

from tracker import colecoes, estudo, servicos
from tracker.models import Registro


def _cadastrar(client):
    return client.post(reverse("cadastro"), {"username": "novo", "first_name": "Nova",
                                             "password1": SENHA})


def test_cadastro_leva_para_boas_vindas(client, db):
    r = _cadastrar(client)
    assert r.url == reverse("boas_vindas")
    html = client.get(r.url).content.decode()
    assert "Boas-vindas, Nova!" in html and "O que você está estudando agora?" in html


def test_boas_vindas_completa(client, db):
    _cadastrar(client)
    r = client.post(reverse("boas_vindas"), {
        "doi_ou_url": DOI_TOMLIN, "titulo": "", "interesses": "GIS, map algebra",
        "dias_por_semana": "3", "publico": "sim"})
    assert r.url == reverse("meus_itens")
    reg = Registro.objects.get()
    assert reg.status == "estudando" and reg.visibilidade == "publico"
    assert sorted(t.nome for t in reg.topicos.all()) == ["gis", "map algebra"]
    u = reg.usuario
    assert estudo.meta_de(u).valor == 3
    assert servicos.perfil_de(u).interesses == "gis, map algebra"
    assert "gis" in client.get(reverse("perfil", args=["novo"])).content.decode()


def test_boas_vindas_sem_item(client, db):
    _cadastrar(client)
    client.post(reverse("boas_vindas"), {"interesses": "", "dias_por_semana": "2",
                                         "publico": "nao"})
    assert not Registro.objects.exists()
    html = client.get(reverse("inicio")).content.decode()
    assert "Primeiros passos" in html


def test_item_so_com_titulo_na_boas_vindas(client, db):
    _cadastrar(client)
    client.post(reverse("boas_vindas"), {"titulo": "Cálculo (Stewart), volume 1",
                                         "dias_por_semana": "4", "publico": "nao"})
    assert Registro.objects.get().item.titulo == "Cálculo (Stewart), volume 1"


def test_proximos_passos_somem_quando_feitos_ou_ocultos(client, logado, criar_usuario):
    ana = logado("ana")
    passos = {p.chave: p.feito for p in servicos.proximos_passos(ana)}
    assert passos == {"item": False, "tempo": False, "colecao": False, "seguir": False}
    r, _ = servicos.adicionar(ana, DOI_TOMLIN)
    estudo.registrar_sessao(ana, r.id, 20)
    colecoes.criar_colecao(ana, "T")
    criar_usuario("bia")
    servicos.seguir(ana, "bia")
    assert servicos.proximos_passos(ana) is None
    # ocultar vale mesmo sem ter feito tudo
    bia = criar_usuario("bia2")
    client.force_login(bia)
    client.post(reverse("ocultar_passos"))
    assert "Primeiros passos" not in client.get(reverse("meus_itens")).content.decode()


def test_quero_estudar_item_sem_link_nao_duplica(client, logado, criar_usuario):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Apostila", visibilidade="publico")
    logado("bia")
    client.post(reverse("quero_estudar", args=[r.item_id]))
    client.post(reverse("quero_estudar", args=[r.item_id]))
    assert Registro.objects.filter(item=r.item).count() == 2  # ana + bia, sem item novo


def test_pratica_na_boas_vindas(client, db):
    _cadastrar(client)
    client.post(reverse("boas_vindas"), {"titulo": "Duolingo — inglês", "pratica": "on",
                                         "dias_por_semana": "5", "publico": "nao"})
    assert Registro.objects.get().item.tipo == "pratica"
