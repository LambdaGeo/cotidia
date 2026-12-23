"""ADR 0128: Consultas, a ligação de estudo entre itens.

Estudando um item, a pessoa liga o que foi consultar: outro item da própria Biblioteca ou um
link solto. A ligação é só dela: outra pessoa e o visitante nunca a veem, nem a nota.
"""

import pytest
from conftest import SENHA
from django.urls import reverse

from tracker import consultas, portabilidade, servicos
from tracker.models import Consulta, Registro, Status, Visibilidade

NOTA = "resposta sobre monads no capítulo 12"


@pytest.fixture
def cenario(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    tutorial, _ = servicos.adicionar(ana, titulo="Tutorial de Haskell", tipo="documentacao",
                                     status=Status.ESTUDANDO, visibilidade=Visibilidade.PUBLICO)
    tutorial.producao = True
    tutorial.save()
    livro, _ = servicos.adicionar(ana, titulo="Learn You a Haskell", tipo="livro",
                                  status=Status.ESTUDANDO, visibilidade=Visibilidade.PUBLICO)
    servicos.seguir(bia, "ana")
    return ana, bia, tutorial, livro


@pytest.mark.django_db
def test_ligar_aparece_nos_dois_lados(client, cenario):
    ana, _, tutorial, livro = cenario
    client.login(username="ana", password=SENHA)
    r = client.post(reverse("ligar_consulta", args=[tutorial.id]),
                    {"para_id": livro.id, "nota": NOTA})
    assert r.status_code == 302 and r["Location"].endswith("#consultas")
    c = Consulta.objects.get()
    assert (c.de, c.para, c.nota) == (tutorial, livro, NOTA)

    pagina = client.get(reverse("editar_registro", args=[tutorial.id])).content.decode()
    assert "Consultei" in pagina and "Learn You a Haskell" in pagina and NOTA in pagina
    pagina = client.get(reverse("editar_registro", args=[livro.id])).content.decode()
    assert "Consultado ao estudar" in pagina and "Tutorial de Haskell" in pagina


@pytest.mark.django_db
def test_busca_so_na_propria_biblioteca(client, cenario, criar_usuario):
    ana, bia, tutorial, livro = cenario
    servicos.adicionar(bia, titulo="Haskell da Bia", tipo="livro",
                       visibilidade=Visibilidade.PUBLICO)
    achados = consultas.candidatos(ana, tutorial, "haskell")
    assert achados == [livro]  # nem o próprio item, nem o da Bia
    consultas.ligar(ana, tutorial.id, livro.id)
    assert consultas.candidatos(ana, tutorial, "haskell") == []  # já ligado sai da busca

    client.login(username="ana", password=SENHA)
    pagina = client.get(reverse("editar_registro", args=[tutorial.id]) + "?consulta=nada")
    assert "Nada na sua Biblioteca" in pagina.content.decode()


@pytest.mark.django_db
def test_nao_liga_item_de_outra_pessoa_nem_a_si_mesmo(cenario):
    ana, bia, tutorial, livro = cenario
    do_bia, _ = servicos.adicionar(bia, titulo="Só da Bia", tipo="livro")
    with pytest.raises(consultas.NaoPode):
        consultas.ligar(ana, tutorial.id, do_bia.id)
    with pytest.raises(consultas.NaoPode):
        consultas.ligar(bia, do_bia.id, livro.id)
    with pytest.raises(consultas.NaoPode):
        consultas.ligar(ana, tutorial.id, tutorial.id)
    consultas.ligar(ana, tutorial.id, livro.id)
    with pytest.raises(consultas.NaoPode):
        consultas.ligar(ana, tutorial.id, livro.id)
    assert Consulta.objects.count() == 1


@pytest.mark.django_db
def test_link_solto_nao_entra_na_biblioteca(client, cenario):
    ana, _, tutorial, _ = cenario
    antes = Registro.objects.filter(usuario=ana).count()
    client.login(username="ana", password=SENHA)
    client.post(reverse("link_consulta", args=[tutorial.id]),
                {"url": "stackoverflow.com/q/123", "titulo": "", "nota": "monads"})
    c = Consulta.objects.get()
    assert c.link_solto and c.url == "https://stackoverflow.com/q/123"
    assert c.titulo == "stackoverflow.com"  # sem título, fica o endereço do site
    assert Registro.objects.filter(usuario=ana).count() == antes
    pagina = client.get(reverse("editar_registro", args=[tutorial.id])).content.decode()
    assert "https://stackoverflow.com/q/123" in pagina and "Pôr na Biblioteca" in pagina


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["javascript:alert(1)", "ftp://exemplo.org/a", "não é link"])
def test_link_invalido(cenario, url):
    ana, _, tutorial, _ = cenario
    with pytest.raises(consultas.NaoPode):
        consultas.guardar_link(ana, tutorial.id, url)
    assert not Consulta.objects.exists()


@pytest.mark.django_db
def test_por_na_biblioteca(client, cenario):
    ana, _, tutorial, _ = cenario
    c = consultas.guardar_link(ana, tutorial.id, "https://exemplo.org/artigo",
                               "Um artigo", nota=NOTA)
    client.login(username="ana", password=SENHA)
    r = client.post(reverse("consulta_para_biblioteca", args=[c.id]), {"volta": tutorial.id})
    assert r["Location"].endswith(reverse("editar_registro", args=[tutorial.id]) + "#consultas")
    c.refresh_from_db()
    assert not c.link_solto and c.url == "" and c.nota == NOTA
    assert c.para.usuario == ana and c.para.item.titulo == "Um artigo"
    assert c.para.status == Status.QUERO_ESTUDAR


@pytest.mark.django_db
def test_nota_e_desligar_pelos_dois_lados(client, cenario):
    ana, _, tutorial, livro = cenario
    c = consultas.ligar(ana, tutorial.id, livro.id)
    client.login(username="ana", password=SENHA)
    r = client.post(reverse("nota_consulta", args=[c.id]), {"nota": NOTA, "volta": livro.id})
    assert r["Location"].endswith(reverse("editar_registro", args=[livro.id]) + "#consultas")
    c.refresh_from_db()
    assert c.nota == NOTA
    client.post(reverse("desligar_consulta", args=[c.id]), {"volta": livro.id})
    assert not Consulta.objects.exists()
    assert Registro.objects.filter(pk__in=[tutorial.id, livro.id]).count() == 2


@pytest.mark.django_db
def test_remover_registro_leva_a_ligacao(cenario):
    ana, _, tutorial, livro = cenario
    consultas.ligar(ana, tutorial.id, livro.id)
    livro.delete()
    assert not Consulta.objects.exists()


@pytest.mark.django_db
def test_outra_pessoa_e_visitante_nunca_veem(client, cenario):
    ana, bia, tutorial, livro = cenario
    consultas.ligar(ana, tutorial.id, livro.id, nota=NOTA)
    consultas.guardar_link(ana, tutorial.id, "https://exemplo.org/x", "Link secreto", "nota-x")
    paginas = [reverse("perfil", args=["ana"]), reverse("item", args=[tutorial.item_id]),
               reverse("item", args=[livro.item_id]),
               reverse("referencias", args=[tutorial.item_id]), reverse("feed")]
    for quem in ("bia", None):
        client.logout()
        if quem:
            client.login(username=quem, password=SENHA)
        for url in paginas:
            corpo = client.get(url).content.decode()
            assert NOTA not in corpo and "Link secreto" not in corpo and "Consultei" not in corpo
    # A Bia não mexe nas consultas da Ana.
    client.login(username="bia", password=SENHA)
    c = Consulta.objects.filter(para__isnull=False).get()
    assert client.post(reverse("desligar_consulta", args=[c.id])).status_code == 404
    assert client.post(reverse("ligar_consulta", args=[tutorial.id]),
                       {"para_id": livro.id}).status_code == 404
    assert Consulta.objects.count() == 2


@pytest.mark.django_db
def test_na_obra_produzindo_vem_antes_das_referencias(client, cenario):
    ana, _, tutorial, livro = cenario
    client.login(username="ana", password=SENHA)
    pagina = client.get(reverse("editar_registro", args=[tutorial.id])).content.decode()
    assert pagina.index('id="consultas"') < pagina.index('id="referencias"')
    pagina = client.get(reverse("editar_registro", args=[livro.id])).content.decode()
    assert pagina.index('id="referencias"') < pagina.index('id="consultas"')


@pytest.mark.django_db
def test_backup_json_leva_e_traz(cenario, criar_usuario):
    ana, _, tutorial, livro = cenario
    consultas.ligar(ana, tutorial.id, livro.id, nota=NOTA)
    consultas.guardar_link(ana, tutorial.id, "https://exemplo.org/x", "Um link", "nota-x")
    dados = portabilidade.exportar(ana)
    assert len(dados["consultas"]) == 2
    assert {c["nota"] for c in dados["consultas"]} == {NOTA, "nota-x"}

    carla = criar_usuario("carla")
    resumo = portabilidade.importar(carla, dados)
    assert resumo.consultas_novas == 2
    c = Consulta.objects.get(usuario=carla, para__isnull=False)
    assert (c.de.item.titulo, c.para.item.titulo, c.nota) == (
        "Tutorial de Haskell", "Learn You a Haskell", NOTA)
    assert Consulta.objects.get(usuario=carla, para=None).url == "https://exemplo.org/x"
    assert portabilidade.importar(carla, dados).consultas_novas == 0  # não duplica


@pytest.mark.django_db
def test_backup_de_colecao_so_leva_consulta_com_as_duas_pontas(cenario):
    from tracker.models import Colecao, Entrada

    ana, _, tutorial, livro = cenario
    consultas.ligar(ana, tutorial.id, livro.id)
    col = Colecao.objects.create(usuario=ana, nome="Só o tutorial")
    Entrada.objects.create(colecao=col, registro=tutorial)
    assert portabilidade.exportar(ana, [col.id])["consultas"] == []
