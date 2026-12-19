"""O que os scripts do teste de invasão compartilham: endereço, senha e login."""
import json
import os
import re
import tempfile

import requests

B = os.environ.get("TI_URL", "http://127.0.0.1:8765")
DIR = os.environ.get("TI_DIR", os.path.join(tempfile.gettempdir(), "cotidia-teste-de-invasao"))
SENHA = "Senha-de-teste-forte-123"


def ids():
    with open(os.path.join(DIR, "ids.json")) as f:
        return json.load(f)


def tentar(usuario, senha=SENHA, s=None):
    s = s or requests.Session()
    s.get(B + "/entrar/")
    r = s.post(B + "/entrar/", data={"username": usuario, "password": senha,
               "csrfmiddlewaretoken": s.cookies["csrftoken"]}, allow_redirects=False)
    return s, r


def entrar(usuario):
    s, r = tentar(usuario)
    if r.status_code != 302:
        raise SystemExit(f"{usuario} não entrou: {r.status_code}")
    return s


def sair(s):
    s.post(B + "/sair/", data={"csrfmiddlewaretoken": s.cookies["csrftoken"]},
           allow_redirects=False)


def erro_de_login(r):
    achado = re.findall(r'class="acesso-erro"[^>]*>(.*?)</p>', r.text, re.S)
    return achado[0].strip() if achado else ""


def texto_do_main(html):
    m = html[html.find("<main"):html.find("</main>")]
    m = re.sub(r"<script.*?</script>", "", m, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m))
