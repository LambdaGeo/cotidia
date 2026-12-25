// Cotidia: uso sem rede (ADR 0133).
//
// Fila no aparelho: as respostas da revisão e o tempo da rodada entram numa fila no
// localStorage e vão ao servidor quando dá. Sem rede, com o login vencido ou com o token
// velho, ficam guardados e vão na próxima página aberta com rede (ou quando a rede volta).
// Cada item leva a conta (só vai pela mesma conta), a hora em que aconteceu e um
// identificador: o servidor usa a hora para a agenda e o identificador para não contar duas
// vezes. A fila guarda só números (id do cartão, sabia ou não, segundos), nunca texto.
//
// Também mostra o aviso "Sem conexão" quando a página é a cópia guardada pelo service worker.
(function () {
  "use strict";
  var FILA = "cotidia-fila", RESPOSTAS = "cotidia-respostas";
  var DIA = 86400000, VALIDADE = 7 * DIA;

  function meta(nome) {
    var m = document.querySelector('meta[name="' + nome + '"]');
    return m ? m.content : "";
  }
  var conta = meta("cotidia-conta");

  function ler(chave) {
    try { return JSON.parse(localStorage.getItem(chave) || "[]") || []; } catch (e) { return []; }
  }
  function gravar(chave, valor) {
    try { localStorage.setItem(chave, JSON.stringify(valor)); return true; } catch (e) { return false; }
  }
  function novoId() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    return Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 12);
  }
  function vivos(lista) {
    var agora = Date.now();
    return lista.filter(function (i) { return i && agora - i.quando_ms < VALIDADE; });
  }
  function pendentes(url) {
    return ler(FILA).filter(function (i) { return i.conta === conta && (!url || i.url === url); });
  }
  function avisar() {
    document.dispatchEvent(new CustomEvent("cotidia-fila", { detail: { pendentes: pendentes().length } }));
  }

  // Um envio. fim: sai da fila (deu certo, ou o cartão nem existe mais); senão, fica.
  function enviarUm(item) {
    var dados = new FormData();
    Object.keys(item.campos).forEach(function (k) { dados.append(k, item.campos[k]); });
    dados.append("quando_ms", item.quando_ms);
    dados.append("envio", item.id);
    return fetch(item.url, {
      method: "POST", body: dados, credentials: "same-origin", keepalive: true,
      headers: { "X-CSRFToken": meta("csrf-token") },
    }).then(function (r) {
      var json = (r.headers.get("Content-Type") || "").indexOf("application/json") === 0;
      if (r.ok && json) return r.json().then(function (d) { return { fim: true, dados: d }; });
      if (r.status === 400 || r.status === 404) return { fim: true, dados: null };
      // 401 (login vencido), 403 (token velho), 5xx ou uma página HTML (redirecionou): espera.
      return { fim: false };
    });
  }

  var esperas = {}, esvaziando = null;
  function resolver(id, dados) {
    if (esperas[id]) { esperas[id](dados); delete esperas[id]; }
  }
  function tirar(id) {
    gravar(FILA, ler(FILA).filter(function (i) { return i.id !== id; }));
  }
  function esvaziar() {
    if (!conta) return Promise.resolve();
    if (esvaziando) return esvaziando;
    gravar(FILA, vivos(ler(FILA)));
    var parou = false;
    esvaziando = (async function () {
      var lista = pendentes();
      for (var n = 0; n < lista.length; n++) {
        var item = lista[n], r;
        try { r = await enviarUm(item); } catch (e) { r = { fim: false }; }
        if (!r.fim) { parou = true; break; }
        tirar(item.id);
        resolver(item.id, r.dados);
      }
    })().finally(function () {
      esvaziando = null;
      avisar();
      // O que entrou na fila enquanto ela era esvaziada vai em seguida.
      if (!parou && pendentes().length) setTimeout(esvaziar, 0);
    });
    return esvaziando;
  }

  // Põe na fila e tenta mandar. A promessa traz a resposta do servidor se o envio saiu agora,
  // ou null se ficou guardado para depois.
  function enviar(url, campos) {
    var item = { id: novoId(), conta: conta, url: url, campos: campos, quando_ms: Date.now() };
    var p = new Promise(function (res) { esperas[item.id] = res; });
    var lista = ler(FILA);
    lista.push(item);
    if (!conta || !gravar(FILA, lista)) {
      // Sem como guardar (navegador sem localStorage): manda direto, como antes.
      enviarUm(item).then(function (r) { resolver(item.id, r.fim ? r.dados : null); },
                          function () { resolver(item.id, null); });
      return p;
    }
    avisar();
    // Se a fila já está sendo esvaziada, este item entra na rodada seguinte.
    (esvaziando || Promise.resolve()).then(esvaziar)
      .then(function () { resolver(item.id, null); }, function () { resolver(item.id, null); });
    return p;
  }

  // Respostas dadas neste aparelho (2 dias): a tela Revisar, aberta da cópia guardada, tira
  // os cartões que a pessoa já acertou depois que a cópia foi feita.
  function registrarResposta(cartaoId, sabia) {
    var agora = Date.now();
    var lista = ler(RESPOSTAS).filter(function (r) { return agora - r.ms < 2 * DIA; });
    lista.push({ conta: conta, id: cartaoId, sabia: !!sabia, ms: agora });
    gravar(RESPOSTAS, lista.slice(-500));
  }
  function acertadosDesde(ms) {
    var ids = new Set();
    ler(RESPOSTAS).forEach(function (r) {
      if (r.conta === conta && r.sabia && r.ms > ms) ids.add(r.id);
    });
    return ids;
  }

  window.CotidiaFila = {
    enviar: enviar, esvaziar: esvaziar, pendentes: pendentes,
    registrarResposta: registrarResposta, acertadosDesde: acertadosDesde,
    copiaOffline: function () {
      return document.body ? Number(document.body.dataset.copiaOffline || 0) : 0;
    },
  };

  // O arquivo carrega no <head> (a tela Revisar usa a fila enquanto a página é lida); o que
  // mexe na página espera ela estar pronta.
  window.addEventListener("online", esvaziar);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", prontos);
  else prontos();

  function prontos() {
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "visible") esvaziar();
    });

    // Sair com respostas guardadas: tenta mandar; se não der, pergunta. Sair também apaga as
    // cópias de páginas deste aparelho (o service worker apaga de novo ao ver a página de entrar).
    document.querySelectorAll("form[data-sair]").forEach(function (form) {
      form.addEventListener("submit", function (ev) {
        var sw = navigator.serviceWorker && navigator.serviceWorker.controller;
        if (!pendentes().length) {
          if (sw) sw.postMessage({ tipo: "apagar-copias" });
          return;
        }
        ev.preventDefault();
        esvaziar().then(function () {
          var n = pendentes().length;
          if (n && !confirm((n === 1
              ? "1 resposta da revisão ainda não foi enviada. Ela fica neste aparelho e vai"
              : n + " respostas da revisão ainda não foram enviadas. Elas ficam neste aparelho e vão") +
              " quando você entrar de novo com esta conta. Sair mesmo assim?")) return;
          if (sw) sw.postMessage({ tipo: "apagar-copias" });
          form.submit();
        });
      });
    });

    // Página vinda da cópia guardada: aviso no topo e nada de salvar formulários.
    var copia = window.CotidiaFila.copiaOffline();
    if (copia) {
      var quando = new Date(copia), hoje = new Date();
      var hora = quando.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
      var dia = quando.toDateString() === hoje.toDateString() ? "de hoje, " + hora
        : "de " + quando.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" }) + ", " + hora;
      var funciona = "funcionaSemRede" in document.body.dataset;
      var aviso = document.createElement("div");
      aviso.className = "aviso-sem-rede";
      aviso.setAttribute("role", "status");
      var texto = document.createElement("span");
      texto.textContent = "Sem conexão. Esta é a cópia " + dia + (funciona
        ? ". As respostas ficam guardadas neste aparelho e vão quando a rede voltar."
        : ". Nada que você mudar aqui é salvo.");
      var botao = document.createElement("button");
      botao.type = "button"; botao.className = "link"; botao.textContent = "Tentar de novo";
      botao.addEventListener("click", function () { location.reload(); });
      aviso.appendChild(texto); aviso.appendChild(document.createTextNode(" ")); aviso.appendChild(botao);
      var main = document.querySelector("main");
      if (main) main.insertBefore(aviso, main.firstChild);
      document.querySelectorAll("form").forEach(function (f) {
        if ((f.getAttribute("method") || "get").toLowerCase() !== "post") return;
        f.querySelectorAll("button, input[type=submit]").forEach(function (b) { b.disabled = true; });
        f.addEventListener("submit", function (ev) { ev.preventDefault(); });
      });
    }

    esvaziar();
  }
})();
