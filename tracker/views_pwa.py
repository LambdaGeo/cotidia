"""App instalável (PWA, ADR 0026): manifesto, service worker e página sem conexão.

O service worker não guarda nenhuma página com dados: só a página "sem conexão" e os
ícones. Assim, nada pessoal fica no aparelho além do que o navegador já guarda."""

import json

from django.http import HttpResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.cache import cache_control

VERSAO_CACHE = "cotidia-v1"  # trocar quando mudar o que fica guardado (ex.: página sem conexão)


@cache_control(no_cache=True)  # nome e atalhos mudam; o navegador sempre confere (ADR 0042)
def manifesto(request):
    icones = [
        {"src": static("tracker/icones/icone-192.png"), "sizes": "192x192", "type": "image/png"},
        {"src": static("tracker/icones/icone-512.png"), "sizes": "512x512", "type": "image/png"},
        {"src": static("tracker/icones/icone-mascaravel-512.png"), "sizes": "512x512",
         "type": "image/png", "purpose": "maskable"},
    ]
    dados = {
        "name": "Cotidia",
        "short_name": "Cotidia",
        "description": "Acompanhe o que você estuda: itens, coleções, sessões e progresso.",
        "lang": "pt-BR",
        "id": "/",
        "start_url": reverse("inicio"),
        "scope": "/",
        "display": "standalone",
        "background_color": "#f7f8fa",
        "theme_color": "#1565C0",
        "icons": icones,
        # "Compartilhar" do Android: texto selecionado em outro app vira um cartão.
        "share_target": {
            "action": reverse("novo_cartao"),
            "method": "GET",
            "params": {"title": "title", "text": "text", "url": "url"},
        },
        "shortcuts": [
            {"name": "Biblioteca", "url": reverse("meus_itens")},
            {"name": "Caderno", "url": reverse("caderno")},
            {"name": "Progresso", "url": reverse("progresso")},
            {"name": "Novo cartão", "url": reverse("novo_cartao")},
        ],
    }
    return HttpResponse(json.dumps(dados, ensure_ascii=False),
                        content_type="application/manifest+json; charset=utf-8")


def service_worker(request):
    offline = reverse("offline")
    guardar = [offline, static("tracker/icones/icone-192.png")]
    codigo = f"""// Cotidia: service worker (ADR 0026)
const CACHE = "{VERSAO_CACHE}";
const OFFLINE = "{offline}";
self.addEventListener("install", e => {{
  e.waitUntil(caches.open(CACHE).then(c => c.addAll({json.dumps(guardar)})));
  self.skipWaiting();
}});
self.addEventListener("activate", e => {{
  e.waitUntil(caches.keys().then(ks => Promise.all(
    ks.filter(k => k !== CACHE).map(k => caches.delete(k)))));
  self.clients.claim();
}});
// Páginas sempre da rede (dados atualizados, nada pessoal em cache);
// sem conexão, mostra a página de aviso.
self.addEventListener("fetch", e => {{
  if (e.request.mode !== "navigate") return;
  e.respondWith(fetch(e.request).catch(() => caches.match(OFFLINE)));
}});
"""
    resposta = HttpResponse(codigo, content_type="application/javascript; charset=utf-8")
    resposta["Cache-Control"] = "no-cache"
    resposta["Service-Worker-Allowed"] = "/"
    return resposta


def offline(request):
    return render(request, "tracker/offline.html")
