"""A regra que sustenta o produto: registro privado nunca aparece para outra pessoa."""

from conftest import DOI_TOMLIN

NOTA_SECRETA = "anotação privada da ana"


def _cenario(client, novo_usuario):
    ana, bia = novo_usuario("ana"), novo_usuario("bia")
    item = client.post("/api/itens", json={"doi_ou_url": DOI_TOMLIN}, headers=ana).json()
    privado = client.post(
        "/api/registros",
        json={"item_id": item["id"], "notas": NOTA_SECRETA, "avaliacao": 1},
        headers=ana,
    ).json()
    client.post(
        "/api/registros",
        json={"item_id": item["id"], "avaliacao": 5, "visibilidade": "publico"},
        headers=bia,
    )
    client.post("/api/usuarios/ana/seguir", headers=bia)
    return ana, bia, item, privado


def test_outra_pessoa_recebe_404_no_registro_privado(client, novo_usuario):
    _, bia, _, privado = _cenario(client, novo_usuario)
    url = f"/api/registros/{privado['id']}"
    assert client.get(url, headers=bia).status_code == 404
    assert client.patch(url, json={"notas": "x"}, headers=bia).status_code == 404
    assert client.delete(url, headers=bia).status_code == 404


def test_privado_nao_aparece_em_perfil_feed_nem_pagina(client, novo_usuario):
    _, bia, _, _ = _cenario(client, novo_usuario)
    assert client.get("/api/usuarios/ana").json()["registros"] == []
    assert client.get("/api/feed", headers=bia).json() == []
    assert NOTA_SECRETA not in client.get("/u/ana").text


def test_media_ignora_avaliacoes_privadas(client, novo_usuario):
    _, _, item, _ = _cenario(client, novo_usuario)
    d = client.get(f"/api/itens/{item['id']}").json()
    assert d["media_avaliacao"] == 5
    assert d["num_avaliacoes"] == 1


def test_ao_tornar_publico_aparece_no_feed(client, novo_usuario):
    ana, bia, _, privado = _cenario(client, novo_usuario)
    client.patch(f"/api/registros/{privado['id']}", json={"visibilidade": "publico"}, headers=ana)
    feed = client.get("/api/feed", headers=bia).json()
    assert [r["username"] for r in feed] == ["ana"]


def test_pagina_publica_escapa_html(client, novo_usuario):
    ana = novo_usuario("ana")
    item = client.post("/api/itens", json={"doi_ou_url": DOI_TOMLIN}, headers=ana).json()
    client.post(
        "/api/registros",
        json={"item_id": item["id"], "notas": "<script>alert(1)</script>", "visibilidade": "publico"},
        headers=ana,
    )
    html = client.get("/u/ana").text
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_nao_segue_a_si_mesmo(client, novo_usuario):
    ana = novo_usuario("ana")
    assert client.post("/api/usuarios/ana/seguir", headers=ana).status_code == 422
