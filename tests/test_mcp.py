"""O servidor MCP respeita as mesmas regras das páginas.

Estes testes passam pela aplicação ASGI completa (Starlette + Django), como um
cliente MCP real. As ferramentas rodam em outra thread, por isso o banco precisa
de transaction=True.
"""

import pytest
from conftest import DOI_TOMLIN
from starlette.testclient import TestClient

from tracker import servicos

pytestmark = pytest.mark.django_db(transaction=True)
CABECALHOS = {"Accept": "application/json, text/event-stream"}


@pytest.fixture(autouse=True)
def ia_ligada(settings):
    """O MCP só existe com AT_IA=1 (ADR 0074)."""
    settings.RECURSOS = {**settings.RECURSOS, "ia": True}


@pytest.fixture
def asgi(ia_ligada):
    from config.asgi import criar_aplicacao

    with TestClient(criar_aplicacao(), base_url="http://localhost") as c:
        yield c


@pytest.fixture
def chamar(asgi):
    def _chamar(token, ferramenta, **argumentos):
        h = dict(CABECALHOS)
        if token:
            h["Authorization"] = f"Bearer {token}"
        r = asgi.post(
            "/mcp/",
            headers=h,
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                  "params": {"name": ferramenta, "arguments": argumentos}},
        )
        assert r.status_code == 200, r.text
        resultado = r.json()["result"]
        if resultado.get("isError"):
            return {"erro_mcp": resultado["content"][0]["text"]}
        estruturado = resultado["structuredContent"]
        return estruturado.get("result", estruturado)  # listas vêm em {"result": [...]}

    return _chamar


@pytest.fixture
def token(criar_usuario):
    def criar(username):
        return servicos.criar_token(criar_usuario(username), "claude")[1]

    return criar


def test_lista_as_ferramentas(asgi):
    r = asgi.post("/mcp/", headers=CABECALHOS,
                  json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert {t["name"] for t in r.json()["result"]["tools"]} == {
        "adicionar_item", "atualizar_registro", "listar_meus_itens",
        "buscar_catalogo", "ver_perfil", "atividade_de_quem_sigo",
        "listar_colecoes", "ver_colecao", "criar_colecao", "adicionar_a_colecao",
        "registrar_estudo", "iniciar_estudo", "pausar_estudo", "parar_estudo", "meu_progresso",
        "corrigir_item", "guardar_cartao", "buscar_cartoes",
    }


def test_sem_token_ou_token_invalido_falha(chamar):
    assert "erro_mcp" in chamar(None, "listar_meus_itens")
    assert "erro_mcp" in chamar("at_inventado", "listar_meus_itens")


def test_fluxo_adicionar_e_atualizar(chamar, token):
    t = token("sergio")
    reg = chamar(t, "adicionar_item", doi_ou_url=DOI_TOMLIN, status="estudando", topicos=["GIS"])
    assert reg["item"]["autores"] == ["Tomlin, C. Dana"]
    assert reg["visibilidade"] == "privado" and reg["topicos"] == ["gis"]

    reg = chamar(t, "atualizar_registro", item="cartographic", status="concluido", avaliacao=5)
    assert (reg["status"], reg["avaliacao"]) == ("concluido", 5)
    assert len(chamar(t, "listar_meus_itens", status="concluido")) == 1


def test_trecho_ambiguo_devolve_opcoes(chamar, token):
    t = token("sergio")
    chamar(t, "adicionar_item", doi_ou_url="https://a.org", titulo="Ontologias I")
    chamar(t, "adicionar_item", doi_ou_url="https://b.org", titulo="Ontologias II")
    r = chamar(t, "atualizar_registro", item="ontologias", status="concluido")
    assert r["ambiguo"] is True and len(r["opcoes"]) == 2


def test_nao_altera_registro_de_outra_pessoa(chamar, token):
    ana, bia = token("ana"), token("bia")
    chamar(ana, "adicionar_item", doi_ou_url=DOI_TOMLIN)
    assert "erro" in chamar(bia, "atualizar_registro", item=DOI_TOMLIN, notas="invasão")


def test_ver_perfil_mostra_so_publicos(chamar, token):
    ana, bia = token("ana"), token("bia")
    chamar(ana, "adicionar_item", doi_ou_url=DOI_TOMLIN)
    chamar(ana, "adicionar_item", doi_ou_url="https://c.org", titulo="Curso público", publico=True)
    titulos = [r["item"]["titulo"] for r in chamar(bia, "ver_perfil", username="ana")["registros"]]
    assert titulos == ["Curso público"]


def test_colecao_pelo_mcp(chamar, token):
    t = token("sergio")
    chamar(t, "criar_colecao", nome="Artigo DisSModel")
    r = chamar(t, "adicionar_item", doi_ou_url=DOI_TOMLIN, colecao="dissmodel",
               nota_na_colecao="trabalhos relacionados")
    assert r["colecao"] == "Artigo DisSModel"
    c = chamar(t, "adicionar_a_colecao", colecao="dissmodel", item="cartographic",
               secao="Usadas no artigo")
    assert c["itens"][0]["secao"] == "Usadas no artigo"
    assert c["itens"][0]["nota_na_colecao"] == "trabalhos relacionados"
    assert [x["nome"] for x in chamar(t, "listar_colecoes")] == ["Artigo DisSModel"]


def test_mcp_nao_ve_colecao_de_outra_pessoa(chamar, token):
    ana, bia = token("ana"), token("bia")
    c = chamar(ana, "criar_colecao", nome="Segredo", publica=True)
    assert "erro" in chamar(bia, "ver_colecao", colecao=str(c["colecao_id"]))
    assert "erro" in chamar(bia, "adicionar_a_colecao", colecao=str(c["colecao_id"]), item="x")


def test_estudo_pelo_mcp(chamar, token):
    t = token("sergio")
    chamar(t, "adicionar_item", doi_ou_url=DOI_TOMLIN)
    r = chamar(t, "registrar_estudo", item="cartographic", minutos=40, nota="cap. 2")
    assert r["registrado"]["minutos"] == 40
    assert r["semana_atual"]["dias"] == 1
    assert chamar(t, "iniciar_estudo", item="cartographic")["cronometro"]
    assert chamar(t, "pausar_estudo")["cronometro"]["pausado"] is True
    assert chamar(t, "pausar_estudo", continuar=True)["cronometro"]["pausado"] is False
    assert "aviso" in chamar(t, "parar_estudo")  # menos de 1 minuto
    p = chamar(t, "meu_progresso")
    assert p["total_minutos"] == 40 and p["por_item"][0]["minutos"] == 40


def test_mcp_nao_registra_estudo_em_item_alheio(chamar, token):
    ana, bia = token("ana"), token("bia")
    chamar(ana, "adicionar_item", doi_ou_url=DOI_TOMLIN)
    assert "erro" in chamar(bia, "registrar_estudo", item=DOI_TOMLIN, minutos=10)


def test_tipo_e_correcao_pelo_mcp(chamar, token):
    ana, bia = token("ana"), token("bia")
    r = chamar(ana, "adicionar_item", doi_ou_url="https://youtu.be/x", titulo="Aula RDF",
               tipo="video")
    assert r["item"]["tipo"] == "video"
    r = chamar(ana, "corrigir_item", item="aula rdf", tipo="palestra", ano=2024)
    assert (r["item"]["tipo"], r["item"]["ano"]) == ("palestra", 2024)
    chamar(bia, "adicionar_item", doi_ou_url="https://youtu.be/x")
    assert "erro" in chamar(bia, "corrigir_item", item="aula rdf", titulo="Hackeado")


def test_mcp_usa_visibilidade_padrao(chamar, token):
    from django.contrib.auth import get_user_model

    t = token("ana")
    ana = get_user_model().objects.get(username="ana")
    servicos.atualizar_conta(ana, nome="Ana", bio="", visibilidade_padrao="publico")
    assert chamar(t, "adicionar_item", doi_ou_url=DOI_TOMLIN)["visibilidade"] == "publico"
    r = chamar(t, "adicionar_item", doi_ou_url="https://x.org", titulo="X", publico=False)
    assert r["visibilidade"] == "privado"


def test_secao_pelo_mcp(chamar, token):
    t = token("sergio")
    chamar(t, "criar_colecao", nome="Artigo DisSModel", tipo="projeto")
    chamar(t, "adicionar_item", doi_ou_url=DOI_TOMLIN)
    c = chamar(t, "adicionar_a_colecao", colecao="dissmodel", item="cartographic",
               secao="Trabalhos relacionados")
    assert c["secoes"] == ["Trabalhos relacionados"]
    assert c["itens"][0]["secao"] == "Trabalhos relacionados"


def test_mcp_autores_e_onde(chamar, token):
    t = token("sergio")
    r = chamar(t, "adicionar_item", doi_ou_url="https://www.udemy.com/course/django",
               titulo="Django do zero", tipo="curso", autores=["Lima, Ana"])
    assert r["item"]["onde"] == "Udemy" and r["item"]["autores"] == ["Lima, Ana"]
    r = chamar(t, "corrigir_item", item="django do zero", onde="Coursera",
               autores=["Lima, Ana", "Costa, Sérgio"])
    assert r["item"]["onde"] == "Coursera"
    assert r["item"]["autores"] == ["Lima, Ana", "Costa, Sérgio"]


def test_mcp_registra_onde_parei(chamar, token):
    t = token("sergio")
    chamar(t, "adicionar_item", doi_ou_url="", titulo="Map Algebra", tipo="livro")
    chamar(t, "atualizar_registro", item="map algebra", total=300)
    r = chamar(t, "registrar_estudo", item="map algebra", minutos=40, parei_em=60)
    assert r["item_progresso"]["onde_parei"] == 60 and r["item_progresso"]["faltam"] == 240
    assert r["item_progresso"]["unidade"] == "páginas"


def test_mcp_guarda_e_busca_cartoes(chamar, token):
    t = token("sergio")
    chamar(t, "adicionar_item", doi_ou_url="", titulo="Conversação com IA", tipo="outro")
    r = chamar(t, "guardar_cartao", frente="break the ice", significado="quebrar o gelo",
               exemplo="He told a joke to break the ice.", item="conversação",
               topicos=["inglês"])
    assert r["ja_existia"] is False and r["item"] == "Conversação com IA"
    assert chamar(t, "guardar_cartao", frente="Break  the ice")["ja_existia"] is True
    achados = chamar(t, "buscar_cartoes", texto="gelo")
    assert [c["frente"] for c in achados] == ["break the ice"]


def test_sem_ia_nao_ha_mcp_nem_conectar_ia(settings, client, logado):
    """AT_IA=0, o padrão (ADR 0074): sem /mcp/, sem a página de tokens e sem o menu."""
    from django.urls import reverse

    from config.asgi import criar_aplicacao

    settings.RECURSOS = {**settings.RECURSOS, "ia": False}
    logado("ana")
    assert client.get(reverse("tokens")).status_code == 404
    html = client.get(reverse("conta")).content.decode()
    assert "Conectar IA" not in html
    with TestClient(criar_aplicacao(), base_url="http://localhost") as c:
        r = c.post("/mcp/", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                   headers=CABECALHOS)
        assert r.status_code in (302, 404)
