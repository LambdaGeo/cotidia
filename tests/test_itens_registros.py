from conftest import DOI_TOMLIN


def _registrar(client, h, **campos):
    item = client.post("/api/itens", json={"doi_ou_url": DOI_TOMLIN}, headers=h).json()
    r = client.post("/api/registros", json={"item_id": item["id"], **campos}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def test_item_por_doi_usa_metadados_e_e_reaproveitado(client, novo_usuario):
    ana, bia = novo_usuario("ana"), novo_usuario("bia")
    i1 = client.post("/api/itens", json={"doi_ou_url": f"https://doi.org/{DOI_TOMLIN}"}, headers=ana)
    i2 = client.post("/api/itens", json={"doi_ou_url": DOI_TOMLIN.upper()}, headers=bia)
    assert i1.json()["titulo"].startswith("Geographic Information Systems")
    assert i1.json()["tipo"] == "livro"
    assert i1.json()["id"] == i2.json()["id"]


def test_item_por_url_exige_titulo_e_rejeita_javascript(client, novo_usuario):
    h = novo_usuario("ana")
    assert client.post("/api/itens", json={"doi_ou_url": "https://x.org"}, headers=h).status_code == 422
    r = client.post(
        "/api/itens", json={"doi_ou_url": "javascript:alert(1)", "titulo": "x"}, headers=h
    )
    assert r.status_code == 422
    r = client.post("/api/itens", json={"doi_ou_url": "https://x.org", "titulo": "Curso X"}, headers=h)
    assert r.status_code == 200


def test_so_quem_criou_edita_o_item(client, novo_usuario):
    ana, bia = novo_usuario("ana"), novo_usuario("bia")
    item = client.post("/api/itens", json={"doi_ou_url": DOI_TOMLIN}, headers=ana).json()
    assert client.patch(f"/api/itens/{item['id']}", json={"ano": 1991}, headers=bia).status_code == 403
    assert client.patch(f"/api/itens/{item['id']}", json={"ano": 1991}, headers=ana).status_code == 200


def test_registro_com_topicos_e_filtros(client, novo_usuario):
    h = novo_usuario("ana")
    reg = _registrar(client, h, status="estudando", topicos=["Map Algebra", "GIS", "gis"])
    assert reg["topicos"] == ["gis", "map algebra"]
    assert reg["visibilidade"] == "privado"
    assert len(client.get("/api/registros?topico=gis", headers=h).json()) == 1
    assert client.get("/api/registros?status=concluido", headers=h).json() == []


def test_registro_duplicado_da_conflito(client, novo_usuario):
    h = novo_usuario("ana")
    reg = _registrar(client, h)
    r = client.post("/api/registros", json={"item_id": reg["item"]["id"]}, headers=h)
    assert r.status_code == 409


def test_avaliacao_fora_do_intervalo(client, novo_usuario):
    h = novo_usuario("ana")
    reg = _registrar(client, h)
    assert client.patch(f"/api/registros/{reg['id']}", json={"avaliacao": 7}, headers=h).status_code == 422
