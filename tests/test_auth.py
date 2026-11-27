def test_cadastro_login_e_me(client, novo_usuario):
    h = novo_usuario("sergio")
    r = client.get("/api/me", headers=h)
    assert r.status_code == 200
    assert r.json()["username"] == "sergio"
    assert "senha_hash" not in r.json()


def test_username_repetido_da_conflito(client, novo_usuario):
    novo_usuario("ana")
    r = client.post(
        "/api/auth/cadastro", json={"username": "ana", "nome": "Outra", "senha": "12345678"}
    )
    assert r.status_code == 409


def test_senha_errada(client, novo_usuario):
    novo_usuario("ana")
    r = client.post("/api/auth/login", json={"username": "ana", "senha": "errada-123"})
    assert r.status_code == 401


def test_rotas_protegidas_exigem_token(client):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/registros").status_code == 401
    assert client.get("/api/me", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_token_pessoal_nao_vale_como_jwt_na_api(client, novo_usuario):
    h = novo_usuario("ana")
    token = client.post("/api/me/tokens", json={"nome": "mcp"}, headers=h).json()["token"]
    assert token.startswith("at_")
    assert client.get("/api/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
