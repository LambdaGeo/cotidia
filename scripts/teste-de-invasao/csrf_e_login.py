"""CSRF, redirecionamento para fora, página de erro, admin, enumeração e limite de login."""
import requests
from comum import B, entrar, erro_de_login, tentar

bob = entrar("bob")
r = bob.post(B + "/conta/", data={"nome": "X"}, allow_redirects=False)
print("CSRF sem token:", r.status_code)
r = bob.post(B + "/conta/", data={"nome": "X", "csrfmiddlewaretoken": bob.cookies["csrftoken"]},
             headers={"Origin": "https://evil.example"}, allow_redirects=False)
print("CSRF de outro site:", r.status_code)
a = requests.Session()
a.get(B + "/entrar/")
r = a.post(B + "/entrar/?next=https://evil.example/",
           data={"username": "bob", "password": "Senha-de-teste-forte-123",
                 "csrfmiddlewaretoken": a.cookies["csrftoken"]}, allow_redirects=False)
print("next para fora vai para:", r.headers.get("Location"))
r = a.get(B + "/termo/aceitar/?proximo=//evil.example/", allow_redirects=False)
print("proximo para fora vai para:", r.headers.get("Location"))
r = requests.get(B + "/nao-existe/", timeout=10)
print("404 sem depuração:", r.status_code, "Traceback" not in r.text)
print("admin para o Bob:", bob.get(B + "/admin/", allow_redirects=False).status_code)
r = requests.get(B + "/admin/", allow_redirects=False, timeout=10)
print("admin sem login:", r.status_code)
for nome in ("bob", "conta-que-nao-existe"):
    for i in range(7):
        _, r = tentar(nome, f"errada{i}")
    print(f"7 erros com {nome}:", r.status_code, erro_de_login(r)[:60])
