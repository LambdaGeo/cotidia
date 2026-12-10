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
// Avisos do cronômetro (ADR 0093). Todo push mostra uma notificação: o Safari do iPhone
// cancela a assinatura de quem recebe push sem mostrar nada.
self.addEventListener("push", e => {{
  let d = {{}};
  try {{ d = e.data ? e.data.json() : {{}}; }} catch (_) {{}}
  e.waitUntil(self.registration.showNotification(d.titulo || "Cotidia", {{
    body: d.corpo || "", tag: d.etiqueta || "cronometro", renotify: true,
    icon: ICONE, badge: SELO, lang: "pt-BR", data: {{ url: d.url || "/" }},
  }}));
}});
// Botões da notificação fixa (ADR 0094): age no servidor com o token assinado e troca a
// notificação pelo novo estado; as páginas abertas recarregam quando voltarem à tela.
const ICONE = {json.dumps(static("tracker/icones/icone-192.png"))};
const SELO = {json.dumps(static("tracker/icones/selo-96.png"))};
function mostrarFixa(n) {{
  const opcoes = {{ body: n.corpo, tag: n.etiqueta, silent: true, renotify: false,
    icon: ICONE, badge: SELO, lang: "pt-BR", actions: n.acoes || [],
    data: {{ url: n.url, token: n.token, fixa: true }} }};
  if (n.timestamp) opcoes.timestamp = n.timestamp;
  return self.registration.showNotification(n.titulo, opcoes);
}}
self.addEventListener("message", e => {{
  if (e.data && e.data.tipo === "fixa") e.waitUntil(mostrarFixa(e.data.notificacao));
}});
async function agir(notificacao, acao) {{
  const dados = notificacao.data || {{}};
  let r = {{}};
  try {{
    const resp = await fetch({json.dumps(reverse("avisos_acao"))}, {{ method: "POST",
      headers: {{ "Content-Type": "application/json" }}, credentials: "same-origin",
      body: JSON.stringify({{ token: dados.token, acao }}) }});
    r = await resp.json();
  }} catch (_) {{ r = {{ fim: "Sem conexão: abra o Cotidia para continuar." }}; }}
  if (r.notificacao) await mostrarFixa(r.notificacao);
  else await self.registration.showNotification(r.fim ? "Cotidia" : "Não deu certo", {{
    body: r.fim || r.erro || "", tag: notificacao.tag, silent: true, icon: ICONE, badge: SELO,
    lang: "pt-BR", data: {{ url: dados.url || "/" }} }});
  const cs = await clients.matchAll({{ type: "window", includeUncontrolled: true }});
  cs.forEach(c => c.postMessage({{ tipo: "cronometro-mudou" }}));
}}
// Tocar no aviso: volta para o Cotidia aberto ou abre um novo.
self.addEventListener("notificationclick", e => {{
  if (e.action) {{ e.waitUntil(agir(e.notification, e.action)); return; }}
  e.notification.close();
  const destino = (e.notification.data && e.notification.data.url) || "/";
  const url = new URL(destino, self.location.origin).href;
  e.waitUntil(clients.matchAll({{ type: "window", includeUncontrolled: true }}).then(cs => {{
    for (const c of cs) {{
      if (new URL(c.url).origin === self.location.origin && "focus" in c)
        return c.focus().then(() => c.navigate(c.url)).catch(() => null);  // recarrega a barra
    }}
    return clients.openWindow(url);
  }}));
}});
"""
    resposta = HttpResponse(codigo, content_type="application/javascript; charset=utf-8")
    resposta["Cache-Control"] = "no-cache"
    resposta["Service-Worker-Allowed"] = "/"
    return resposta


def offline(request):
    return render(request, "tracker/offline.html")
