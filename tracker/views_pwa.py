"""App instalável (PWA, ADR 0026): manifesto, service worker e página sem conexão.

Uso sem rede (ADR 0133): as páginas vêm sempre da rede primeiro. O service worker guarda uma
cópia só das páginas de leitura marcadas com @guardar_offline (até 30, por até 7 dias ou o
prazo do login, o que for menor) e mostra a cópia quando a rede falha. As cópias são da conta
que as abriu: mudou a conta, ou chegou uma página de quem não entrou (saiu, login vencido),
elas são apagadas. Com AT_OFFLINE=0 nada disso é guardado (servidor de turma)."""

import json

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.cache import cache_control

from . import offline as offline_

VERSAO_CACHE = "cotidia-v2"  # trocar quando mudar o que fica guardado (ex.: página sem conexão)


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
    validade_ms = min(7 * 24 * 3600, settings.SESSION_COOKIE_AGE) * 1000
    estatico = "/" + settings.STATIC_URL.lstrip("/")
    codigo = f"""// Cotidia: service worker (ADRs 0026 e 0133)
const CACHE = "{VERSAO_CACHE}";
const PAGINAS = "cotidia-paginas", ESTATICOS = "cotidia-estaticos";
const OFFLINE = "{offline}";
const GUARDAR = {json.dumps(offline_.paginas_ligadas())};
const VALIDADE_MS = {validade_ms}, MAX_PAGINAS = 30, MAX_ESTATICOS = 80;
const ESTATICO = {json.dumps(estatico)};
const CHAVE_CONTA = "/__cotidia_conta__";
self.addEventListener("install", e => {{
  e.waitUntil(caches.open(CACHE).then(c => c.addAll({json.dumps(guardar)})));
  self.skipWaiting();
}});
self.addEventListener("activate", e => {{
  const ficam = GUARDAR ? [CACHE, PAGINAS, ESTATICOS] : [CACHE];
  e.waitUntil(caches.keys().then(ks => Promise.all(
    ks.filter(k => !ficam.includes(k)).map(k => caches.delete(k)))));
  self.clients.claim();
}});
// Páginas: sempre da rede primeiro. Uma página de leitura (cabeçalho X-Cotidia-Guardar) vira
// cópia; sem rede, mostra a cópia (se for da mesma conta e nova o bastante) ou o aviso.
self.addEventListener("fetch", e => {{
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (req.mode === "navigate") {{ e.respondWith(navegar(e)); return; }}
  if (GUARDAR && url.pathname.startsWith(ESTATICO)) e.respondWith(estatico(e));
}});
async function navegar(e) {{
  try {{
    const resp = await fetch(e.request);
    e.waitUntil(guardarCopia(e.request, resp.clone()).catch(() => {{}}));
    return resp;
  }} catch (_) {{
    const copia = GUARDAR ? await copiaDe(e.request).catch(() => null) : null;
    return copia || (await caches.match(OFFLINE)) || Response.error();
  }}
}}
const apagarCopias = () => caches.delete(PAGINAS);
async function guardarCopia(req, resp) {{
  const conta = resp.headers.get("X-Cotidia-Conta");
  if (conta === null) return;  // não é página do Cotidia (um download, por exemplo)
  if (!conta) return apagarCopias();  // quem abriu não entrou: saiu ou o login venceu
  if (!GUARDAR) return;
  const c = await caches.open(PAGINAS);
  const marca = await c.match(CHAVE_CONTA);
  const antiga = marca ? await marca.text() : null;
  if (antiga !== conta) {{
    await apagarCopias();
    if (resp.headers.get("X-Cotidia-Guardar") !== "1") return;
  }}
  if (resp.headers.get("X-Cotidia-Guardar") !== "1" || resp.status !== 200) return;
  const nova = await caches.open(PAGINAS);
  await nova.put(CHAVE_CONTA, new Response(conta));
  const h = new Headers(resp.headers);
  h.set("X-Cotidia-Guardado-Em", String(Date.now()));
  h.delete("Content-Length"); h.delete("Content-Encoding");
  const corpo = await resp.text();
  await nova.delete(req.url);  // a cópia nova vai para o fim da fila de idade
  await nova.put(req.url, new Response(corpo, {{ status: 200, headers: h }}));
  const paginas = (await nova.keys()).filter(k => new URL(k.url).pathname !== CHAVE_CONTA);
  for (const k of paginas.slice(0, Math.max(0, paginas.length - MAX_PAGINAS))) await nova.delete(k);
}}
async function copiaDe(req) {{
  const c = await caches.open(PAGINAS);
  const r = await c.match(req.url);
  if (!r) return null;
  const em = Number(r.headers.get("X-Cotidia-Guardado-Em") || 0);
  if (Date.now() - em > VALIDADE_MS) {{ await c.delete(req.url); return null; }}
  // A página fica sabendo que é a cópia (o aviso "Sem conexão" vem de fila.js).
  const html = (await r.text()).replace("<body", '<body data-copia-offline="' + em + '"');
  return new Response(html, {{ status: 200, headers: r.headers }});
}}
// Estáticos (CSS, ícones, fila.js): a cópia na hora e a versão nova em seguida. No servidor
// eles têm o hash do conteúdo no nome, então uma mudança já chega com outro endereço.
async function estatico(e) {{
  const c = await caches.open(ESTATICOS);
  const guardado = await c.match(e.request);
  const rede = fetch(e.request).then(async r => {{
    if (r.ok && r.type === "basic") {{
      await c.put(e.request, r.clone());
      const ks = await c.keys();
      for (const k of ks.slice(0, Math.max(0, ks.length - MAX_ESTATICOS))) await c.delete(k);
    }}
    return r;
  }});
  if (guardado) {{ e.waitUntil(rede.catch(() => {{}})); return guardado; }}
  return rede;
}}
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
  // Sair (ADR 0133): a página pede para apagar as cópias deste aparelho.
  if (e.data && e.data.tipo === "apagar-copias") e.waitUntil(apagarCopias());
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
