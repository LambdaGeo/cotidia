"""Os cinco achados de 19/12/2026 e o B5, aceito (ver docs/seguranca)."""
import re
import time

import requests
from comum import SENHA, B, entrar, ids, sair, tentar, texto_do_main

col = f"/colecoes/{ids()['cpub']}/"
t = texto_do_main(entrar("bob").get(B + col).text)
print("M1 o Bob vê item privado ou minutos:", "2 itens" in t or bool(re.search(r"\bmin\b", t)))
ana = entrar("ana")
for c in ana.cookies:
    if c.name == "sessionid":
        print("B3 sessão dura (h):", round((c.expires - time.time()) / 3600))
sair(ana)
for i in range(6):
    tentar("ana", f"errada{i}")
_, r = tentar("ana", SENHA, ana)
print("B1 Ana no navegador dela depois de 6 erros de um colega:", r.status_code == 302)
_, r = tentar("ana")
print("B1 Ana num navegador novo (pausada, como antes):", r.status_code)
lab = requests.Session()
lab.cookies.set("at_aparelho", ana.cookies["at_aparelho"])
for i in range(6):
    tentar("ana", f"lab{i}", lab)
_, r = tentar("ana", SENHA, ana)
print("B5 (aceito) Ana pausada depois de erros num computador onde ela entrou:", r.status_code)
s = entrar("chefe")
fora = s.get(B + "/admin/", allow_redirects=False).status_code
print("B4 admin fora da rede do Tailscale:", fora)
print("B4 admin com X-Forwarded-For anexado por proxy:",
      s.get(B + "/admin/", headers={"X-Forwarded-For": "100.64.1.2, 203.0.113.9"},
            allow_redirects=False).status_code)
