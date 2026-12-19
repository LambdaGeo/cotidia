"""Controle de acesso: visitante e Bob contra todas as rotas, com os números da Ana.

Procura nas respostas a palavra SEGREDO e o título do item privado da Ana."""
import re

import requests
from comum import B, entrar, ids
from django.urls import get_resolver

VAZAMENTO = (b"SEGREDO", b"Livro privado da Ana")
P = re.compile(r"<(?:\w+:)?(\w+)>")


def rotas():
    achadas = []

    def andar(padroes, prefixo=""):
        for p in padroes:
            if hasattr(p, "url_patterns"):
                andar(p.url_patterns, prefixo + str(p.pattern))
            else:
                achadas.append(prefixo + str(p.pattern))
    andar(get_resolver().url_patterns)
    return sorted({r for r in achadas if not r.startswith("admin") and "(?P" not in r})


def main():
    n = ids()
    valores = {"registro_id": n["rp"], "item_id": n["it"], "colecao_id": n["cpriv"],
               "username": "ana", "tabela": "autores"}
    lista = rotas()

    def url(r):
        return B + "/" + P.sub(lambda m: str(valores.get(m.group(1), 1)), r)

    anon = requests.Session()
    abertas = [r for r in lista if anon.get(url(r), allow_redirects=False).status_code == 200]
    vaz_anon = [r for r in lista if any(v in anon.get(url(r)).content for v in VAZAMENTO)]
    print(f"rotas: {len(lista)}; abertas sem login: {abertas}")
    print("vazamentos para visitante:", vaz_anon)

    bob = entrar("bob")
    tok = bob.cookies["csrftoken"]
    vaz = []
    for r in lista:
        for metodo in ("get", "post"):
            kw = {}
            if metodo == "post":
                kw = {"data": {"csrfmiddlewaretoken": tok, "notas": "HACK", "nome": "HACK",
                               "visibilidade": "publico", "acao": "excluir", "frente": "HACK"},
                      "headers": {"X-CSRFToken": tok}}
            resp = getattr(bob, metodo)(url(r), **kw)
            if any(v in resp.content for v in VAZAMENTO):
                vaz.append(f"{metodo} {r} {resp.status_code}")
    print("vazamentos para o Bob:", vaz)


if __name__ == "__main__":
    import os
    import sys

    import django
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    main()
