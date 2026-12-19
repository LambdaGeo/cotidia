"""Script injetado em perfil e coleção: tem de sair escapado."""
from comum import B, entrar

P1, P2, P3 = "<script>alert(1)</script>", "<img src=x onerror=alert(2)>", "[x](javascript:alert(3))"
bob = entrar("bob")
t = bob.cookies["csrftoken"]
bob.post(B + "/conta/", data={"csrfmiddlewaretoken": t, "nome": "Bob " + P2, "bio": P1 + P2,
         "interesses": P2, "visibilidade_padrao": "publico", "constancia_para": "todos"})
r = bob.post(B + "/colecoes/", data={"csrfmiddlewaretoken": t, "nome": "Col " + P1,
             "descricao": P2 + " " + P3, "visibilidade": "publico"}, allow_redirects=False)
ana = entrar("ana")
for u in ["/u/bob/", r.headers.get("Location"), "/pessoas/"]:
    h = ana.get(B + u).text.replace('"', "").replace("'", "")
    crus = [p for p in (P1, P2, "href=javascript") if p in h]
    print(u, "sem nada cru" if not crus else f"CRU: {crus}")
