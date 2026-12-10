"""Avisos do cronômetro por Web Push (ADR 0093)."""

import base64
import io
import json
import os
from datetime import timedelta

import pytest
from conftest import DOI_TOMLIN
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from tracker import avisos, estudo, servicos
from tracker.models import Assinatura, Cronometro

RECURSOS_COM_AVISOS = {"social": True, "cadastro": True, "login": True, "desktop": False,
                       "avisos": True}


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _chaves_vapid() -> dict:
    saida = io.StringIO()
    call_command("gerar_vapid", stdout=saida, stderr=io.StringIO())
    linhas = dict(linha.split("=", 1) for linha in saida.getvalue().splitlines()[:2])
    return {"VAPID_PUBLICA": linhas["AT_VAPID_PUBLICA"],
            "VAPID_PRIVADA": linhas["AT_VAPID_PRIVADA"],
            "VAPID_CONTATO": "mailto:teste@exemplo.org"}


@pytest.fixture
def com_avisos(settings):
    for k, v in _chaves_vapid().items():
        setattr(settings, k, v)
    settings.RECURSOS = RECURSOS_COM_AVISOS


@pytest.fixture
def enviados(monkeypatch):
    """Troca o envio real por uma lista: nada de rede."""
    lista = []
    monkeypatch.setattr(avisos, "_enviar_para", lambda a, dados: lista.append(
        (a.usuario_id, json.loads(dados))) or True)
    return lista


@pytest.fixture
def ana(criar_usuario):
    u = criar_usuario("ana")
    r, _ = servicos.adicionar(u, DOI_TOMLIN)
    Assinatura.objects.create(usuario=u, endpoint="https://push.exemplo/1", p256dh="x",
                              auth="y")
    return u, r


def _assinatura_de_navegador() -> dict:
    chave = ec.generate_private_key(ec.SECP256R1())
    publica = chave.public_key().public_bytes(serialization.Encoding.X962,
                                              serialization.PublicFormat.UncompressedPoint)
    return {"endpoint": "https://fcm.googleapis.com/fcm/send/abc",
            "keys": {"p256dh": _b64(publica), "auth": _b64(os.urandom(16))}}


# --- Quando cada aviso é devido ----------------------------------------------------


def test_fim_do_bloco_avisa_uma_vez(ana, enviados):
    u, r = ana
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    assert avisos.enviar_devidos(t0 + timedelta(minutes=24)) == 0
    assert avisos.enviar_devidos(t0 + timedelta(minutes=25, seconds=5)) == 1
    assert enviados[0][1]["titulo"] == "Bloco 1 concluído"
    assert "Hora da pausa" in enviados[0][1]["corpo"]
    assert avisos.enviar_devidos(t0 + timedelta(minutes=25, seconds=20)) == 0  # não repete


def test_bloco_avisado_tarde_demais_nao_sai(ana, enviados):
    u, r = ana
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    assert avisos.enviar_devidos(t0 + timedelta(minutes=40)) == 0  # servidor ficou fora


def test_pausar_adia_o_fim_do_bloco(ana, enviados):
    u, r = ana
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    estudo.pausar_cronometro(u, agora=t0 + timedelta(minutes=10))
    estudo.retomar_cronometro(u, agora=t0 + timedelta(minutes=12))  # 2 min parado
    # Sem reagendar nada: o bloco agora acaba em t0 + 27 min.
    assert avisos.enviar_devidos(t0 + timedelta(minutes=26)) == 0
    assert avisos.enviar_devidos(t0 + timedelta(minutes=27, seconds=1)) == 1


def test_fim_da_pausa_e_proximo_bloco(ana, enviados):
    u, r = ana
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    avisos.enviar_devidos(t0 + timedelta(minutes=25))
    estudo.pausar_cronometro(u, agora=t0 + timedelta(minutes=26))
    assert avisos.enviar_devidos(t0 + timedelta(minutes=30)) == 0
    assert avisos.enviar_devidos(t0 + timedelta(minutes=31)) == 1
    assert enviados[-1][1]["titulo"] == "A pausa acabou"
    estudo.mais_um_bloco(u, agora=t0 + timedelta(minutes=32))
    assert avisos.enviar_devidos(t0 + timedelta(minutes=57)) == 1
    assert enviados[-1][1]["titulo"] == "Bloco 2 concluído"


def test_parar_no_foco_nao_avisa_fim_da_pausa(ana, enviados, client):
    u, r = ana
    client.force_login(u)
    estudo.iniciar_cronometro(u, r.id, foco=True)
    client.post(reverse("pausar_cronometro"), {"acao": "encerrar"})
    c = Cronometro.objects.get(usuario=u)
    assert avisos.enviar_devidos(c.pausado_em + timedelta(minutes=6)) == 0


def test_cronometro_esquecido(ana, enviados):
    u, r = ana
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0)
    assert avisos.enviar_devidos(t0 + timedelta(minutes=119)) == 0
    assert avisos.enviar_devidos(t0 + timedelta(hours=2, minutes=1)) == 1
    assert enviados[0][1]["titulo"] == "Ainda estudando?"
    assert avisos.enviar_devidos(t0 + timedelta(hours=3)) == 0


def test_sessao_parada_sem_salvar(ana, enviados):
    u, r = ana
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0)
    estudo.pausar_cronometro(u, agora=t0 + timedelta(minutes=40))
    assert avisos.enviar_devidos(t0 + timedelta(minutes=69)) == 0
    assert avisos.enviar_devidos(t0 + timedelta(minutes=71)) == 1
    assert enviados[0][1]["titulo"] == "Sessão ainda não salva"
    assert "40 min" in enviados[0][1]["corpo"]
    # Continuou e pausou de novo: é outra parada, outro aviso.
    estudo.retomar_cronometro(u, agora=t0 + timedelta(minutes=80))
    estudo.pausar_cronometro(u, agora=t0 + timedelta(minutes=90))
    assert avisos.enviar_devidos(t0 + timedelta(minutes=121)) == 1


def test_parar_ou_descartar_cancela_tudo(ana, enviados):
    u, r = ana
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    estudo.descartar_cronometro(u)
    assert avisos.enviar_devidos(t0 + timedelta(minutes=25, seconds=5)) == 0


def test_sem_aparelho_nao_calcula_nada(criar_usuario, enviados):
    u = criar_usuario("bia")
    r, _ = servicos.adicionar(u, DOI_TOMLIN)
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    assert avisos.enviar_devidos(t0 + timedelta(minutes=26)) == 0


def test_aviso_vai_para_todos_os_aparelhos_da_pessoa(ana, enviados, criar_usuario):
    u, r = ana
    Assinatura.objects.create(usuario=u, endpoint="https://push.exemplo/2", p256dh="x", auth="y")
    outra = criar_usuario("caio")
    Assinatura.objects.create(usuario=outra, endpoint="https://push.exemplo/3", p256dh="x",
                              auth="y")
    t0 = timezone.now()
    estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    avisos.enviar_devidos(t0 + timedelta(minutes=25, seconds=1))
    assert [uid for uid, _ in enviados] == [u.id, u.id]


# --- Envio de verdade (sem rede) ------------------------------------------------------


class _Resposta:
    def __init__(self, status):
        self.status_code, self.text, self.headers, self.reason = status, "", {}, ""


def test_envio_cifra_e_assina_com_as_chaves_geradas(com_avisos, criar_usuario, monkeypatch):
    import requests

    chamadas = []
    monkeypatch.setattr(requests, "post", lambda url, **kw: chamadas.append((url, kw))
                        or _Resposta(201))
    u = criar_usuario("ana")
    avisos.assinar(u, _assinatura_de_navegador(), "Android · Chrome")
    assert avisos.testar(u) == 1
    url, kw = chamadas[0]
    assert url.startswith("https://fcm.googleapis.com/")
    assert kw["headers"]["content-encoding"] == "aes128gcm"
    assert kw["headers"]["authorization"].startswith("vapid t=")
    assert b"Avisos ligados" not in kw["data"]  # vai cifrado


def test_assinatura_vencida_e_apagada(com_avisos, criar_usuario, monkeypatch):
    import requests

    monkeypatch.setattr(requests, "post", lambda url, **kw: _Resposta(410))
    u = criar_usuario("ana")
    avisos.assinar(u, _assinatura_de_navegador())
    assert avisos.testar(u) == 0
    assert not Assinatura.objects.exists()


# --- Telas e endpoints --------------------------------------------------------------


def test_assinar_e_cancelar_pelo_app(com_avisos, client, logado):
    u = logado("ana")
    dados = _assinatura_de_navegador()
    c = client
    resp = c.post(reverse("avisos_assinar"), json.dumps({"assinatura": dados, "aparelho": "PC"}),
                  content_type="application/json")
    assert resp.status_code == 204
    a = Assinatura.objects.get()
    assert a.usuario == u and a.aparelho == "PC"
    resp = c.post(reverse("avisos_cancelar"), json.dumps({"endpoint": dados["endpoint"]}),
                  content_type="application/json")
    assert resp.status_code == 204 and not Assinatura.objects.exists()


def test_assinatura_invalida(com_avisos, client, logado):
    logado("ana")
    resp = client.post(reverse("avisos_assinar"),
                       json.dumps({"assinatura": {"endpoint": "http://inseguro/"}}),
                       content_type="application/json")
    assert resp.status_code == 400 and not Assinatura.objects.exists()


def test_sem_chaves_os_avisos_nao_existem(client, logado):
    logado("ana")
    resp = client.post(reverse("avisos_assinar"), "{}", content_type="application/json")
    assert resp.status_code == 404
    html = client.get(reverse("conta")).content.decode()
    assert "Avisos do cronômetro" not in html and "pushManager" not in html


def test_conta_e_barra_mostram_os_avisos(com_avisos, client, logado, settings):
    u = logado("ana")
    r, _ = servicos.adicionar(u, DOI_TOMLIN)
    estudo.iniciar_cronometro(u, r.id, foco=True)
    html = client.get(reverse("conta")).content.decode()
    assert "Avisos do cronômetro" in html and "data-avisos-ativar" in html
    assert "quando o bloco acabar" in html  # convite na barra
    assert settings.VAPID_PUBLICA in html


def test_service_worker_mostra_os_avisos(client, db):
    js = client.get(reverse("service_worker")).content.decode()
    assert 'addEventListener("push"' in js and "showNotification" in js
    assert "notificationclick" in js and "selo-96.png" in js


# --- Notificação fixa (Android, ADR 0094) ---------------------------------------------


def _hora(dt):
    return timezone.localtime(dt).strftime("%H:%M")


def test_fixa_no_foco_mostra_ate_quando(ana):
    u, r = ana
    t0 = timezone.now()
    c = estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    n = avisos.notificacao_fixa(c, t0 + timedelta(minutes=5))
    assert n["titulo"] == f"Foco até {_hora(t0 + timedelta(minutes=25))}"
    assert [a["action"] for a in n["acoes"]] == ["pausar", "parar"]
    assert n["etiqueta"] == avisos.ETIQUETA and n["token"]


def test_fixa_em_cada_estado(ana):
    u, r = ana
    t0 = timezone.now()
    c = estudo.iniciar_cronometro(u, r.id, agora=t0, foco=True)
    assert avisos.notificacao_fixa(c, t0 + timedelta(minutes=26))["titulo"] == "Bloco 1 concluído"
    c = estudo.pausar_cronometro(u, agora=t0 + timedelta(minutes=26))
    n = avisos.notificacao_fixa(c, t0 + timedelta(minutes=27))
    assert n["titulo"] == f"Pausa até {_hora(t0 + timedelta(minutes=31))}"
    assert n["acoes"][0]["action"] == "mais_foco"
    estudo.descartar_cronometro(u)
    c = estudo.iniciar_cronometro(u, r.id, agora=t0)
    n = avisos.notificacao_fixa(c, t0 + timedelta(minutes=10))
    assert n["titulo"].startswith("Estudando") and n["timestamp"]
    c = estudo.pausar_cronometro(u, agora=t0 + timedelta(minutes=10))
    n = avisos.notificacao_fixa(c, t0 + timedelta(minutes=11))
    assert n["titulo"] == "Cronômetro pausado" and n["acoes"][0]["action"] == "retomar"


def _acao(client, token, acao):
    return client.post(reverse("avisos_acao"), json.dumps({"token": token, "acao": acao}),
                       content_type="application/json")


def test_botoes_da_notificacao_pausam_e_salvam(com_avisos, ana, criar_usuario):
    from django.test import Client

    u, r = ana
    c = estudo.iniciar_cronometro(u, r.id, agora=timezone.now() - timedelta(minutes=40))
    token = avisos.notificacao_fixa(c)["token"]
    sw = Client(enforce_csrf_checks=True)  # o service worker não manda token CSRF nem precisa
    resp = _acao(sw, token, "pausar")
    assert resp.status_code == 200
    assert resp.json()["notificacao"]["titulo"] == "Cronômetro pausado"
    assert Cronometro.objects.get(usuario=u).pausado
    resp = _acao(sw, token, "parar")
    assert "Sessão de 40 min salva" in resp.json()["fim"]
    assert u.sessoes.get().minutos == 40 and not Cronometro.objects.exists()
    # Botão de uma notificação velha: nada acontece.
    assert "já foi encerrado" in _acao(sw, token, "pausar").json()["fim"]


def test_token_de_outra_sessao_ou_falso_nao_vale(com_avisos, ana, client):
    u, r = ana
    c = estudo.iniciar_cronometro(u, r.id)
    velho = avisos.notificacao_fixa(c)["token"]
    estudo.iniciar_cronometro(u, r.id)  # nova sessão, outro cronômetro
    assert "já foi encerrado" in _acao(client, velho, "pausar").json()["fim"]
    assert not Cronometro.objects.get(usuario=u).pausado
    assert _acao(client, velho + "x", "pausar").status_code == 403
    assert _acao(client, velho, "apagar").status_code == 403


def test_pagina_traz_a_notificacao_fixa(com_avisos, client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, DOI_TOMLIN)
    estudo.iniciar_cronometro(u, r.id, foco=True)
    html = client.get(reverse("inicio")).content.decode()
    assert 'id="notificacao-fixa"' in html and "Foco at" in html
    client.post(reverse("pausar_cronometro"), {"acao": "encerrar"})
    assert 'id="notificacao-fixa"' not in client.get(reverse("inicio")).content.decode()


def test_service_worker_trata_os_botoes(client, db):
    js = client.get(reverse("service_worker")).content.decode()
    assert "e.action" in js and "/avisos/acao/" in js and "cronometro-mudou" in js
