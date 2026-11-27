"""O servidor MCP respeita as mesmas regras da API."""

import pytest

from conftest import DOI_TOMLIN

CABECALHOS_MCP = {"Accept": "application/json, text/event-stream"}


@pytest.fixture
def chamar(client):
    def _chamar(token: str | None, ferramenta: str, **argumentos):
        h = dict(CABECALHOS_MCP)
        if token:
            h["Authorization"] = f"Bearer {token}"
        r = client.post(
            "/mcp/",
            headers=h,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": ferramenta, "arguments": argumentos},
            },
        )
        assert r.status_code == 200, r.text
        resultado = r.json()["result"]
        if resultado.get("isError"):
            return {"erro_mcp": resultado["content"][0]["text"]}
        # Ferramentas que devolvem lista vêm embrulhadas em {"result": [...]}.
        estruturado = resultado["structuredContent"]
        return estruturado.get("result", estruturado)

    return _chamar


@pytest.fixture
def token_mcp(client, novo_usuario):
    def criar(username: str) -> str:
        h = novo_usuario(username)
        return client.post("/api/me/tokens", json={"nome": "claude"}, headers=h).json()["token"]

    return criar


def test_lista_as_seis_ferramentas(client):
    r = client.post(
        "/mcp/", headers=CABECALHOS_MCP, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    )
    nomes = {t["name"] for t in r.json()["result"]["tools"]}
    assert nomes == {
        "adicionar_item",
        "atualizar_registro",
        "listar_meus_itens",
        "buscar_catalogo",
        "ver_perfil",
        "atividade_de_quem_sigo",
    }


def test_sem_token_ou_token_invalido_falha(chamar):
    assert "erro_mcp" in chamar(None, "listar_meus_itens")
    assert "erro_mcp" in chamar("at_inventado", "listar_meus_itens")


def test_fluxo_adicionar_e_atualizar(chamar, token_mcp):
    t = token_mcp("sergio")
    reg = chamar(t, "adicionar_item", doi_ou_url=DOI_TOMLIN, status="estudando", topicos=["GIS"])
    assert reg["item"]["autores"] == "C. Dana Tomlin"
    assert reg["visibilidade"] == "privado"

    reg = chamar(t, "atualizar_registro", item="cartographic", status="concluido", avaliacao=5)
    assert reg["status"] == "concluido" and reg["avaliacao"] == 5
    assert len(chamar(t, "listar_meus_itens", status="concluido")) == 1


def test_trecho_ambiguo_devolve_opcoes(chamar, token_mcp):
    t = token_mcp("sergio")
    chamar(t, "adicionar_item", doi_ou_url="https://a.org", titulo="Ontologias I")
    chamar(t, "adicionar_item", doi_ou_url="https://b.org", titulo="Ontologias II")
    r = chamar(t, "atualizar_registro", item="ontologias", status="concluido")
    assert r["ambiguo"] is True
    assert len(r["opcoes"]) == 2


def test_nao_altera_registro_de_outra_pessoa(chamar, token_mcp):
    ana, bia = token_mcp("ana"), token_mcp("bia")
    chamar(ana, "adicionar_item", doi_ou_url=DOI_TOMLIN)
    r = chamar(bia, "atualizar_registro", item=DOI_TOMLIN, notas="invasão")
    assert "erro" in r


def test_ver_perfil_mostra_so_publicos(chamar, token_mcp):
    ana, bia = token_mcp("ana"), token_mcp("bia")
    chamar(ana, "adicionar_item", doi_ou_url=DOI_TOMLIN)  # privado por padrão
    chamar(ana, "adicionar_item", doi_ou_url="https://c.org", titulo="Curso público", publico=True)
    titulos = [r["item"]["titulo"] for r in chamar(bia, "ver_perfil", username="ana")["registros"]]
    assert titulos == ["Curso público"]


def test_token_revogado_deixa_de_valer(client, chamar, novo_usuario):
    h = novo_usuario("ana")
    criado = client.post("/api/me/tokens", json={}, headers=h).json()
    assert chamar(criado["token"], "listar_meus_itens") == []
    client.delete(f"/api/me/tokens/{criado['id']}", headers=h)
    assert "erro_mcp" in chamar(criado["token"], "listar_meus_itens")
