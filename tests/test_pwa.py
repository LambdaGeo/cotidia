"""App instalável (PWA, ADR 0026)."""

import json

from django.contrib.staticfiles import finders
from django.test import override_settings
from django.urls import reverse
from test_desktop import RECURSOS_DESKTOP


def test_manifesto_valido_e_publico(client, db):
    r = client.get(reverse("manifesto"))
    assert r.status_code == 200 and r["Content-Type"].startswith("application/manifest+json")
    m = json.loads(r.content)
    assert m["display"] == "standalone" and m["start_url"] == "/"
    tamanhos = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= tamanhos
    assert any(i.get("purpose") == "maskable" for i in m["icons"])
    for icone in m["icons"]:
        assert finders.find(icone["src"].removeprefix("/static/")), icone["src"]


def test_service_worker_so_guarda_paginas_marcadas(client, db):
    r = client.get(reverse("service_worker"))
    js = r.content.decode()
    assert r["Content-Type"].startswith("application/javascript")
    assert r["Service-Worker-Allowed"] == "/" and r["Cache-Control"] == "no-cache"
    # Na instalação, só a página de aviso e o ícone; páginas com dados só quando marcadas com
    # @guardar_offline e da mesma conta (ADR 0133, tests/test_sem_rede.py).
    assert '"/offline/"' in js and "/meus/" not in js
    assert "X-Cotidia-Guardar" in js


def test_pagina_sem_conexao(client, db):
    assert "Sem conexão" in client.get(reverse("offline")).content.decode()


def test_paginas_apontam_o_manifesto(client, logado):
    logado("ana")
    html = client.get(reverse("meus_itens")).content.decode()
    assert 'rel="manifest" href="/manifest.webmanifest"' in html
    assert "serviceWorker" in html and "apple-touch-icon" in html
    assert 'rel="manifest"' in client.get(reverse("entrar")).content.decode()


@override_settings(RECURSOS=RECURSOS_DESKTOP)
def test_desktop_nao_e_pwa(client, criar_usuario):
    client.force_login(criar_usuario("ana"))
    html = client.get(reverse("meus_itens")).content.decode()
    assert 'rel="manifest"' not in html and "serviceWorker" not in html
