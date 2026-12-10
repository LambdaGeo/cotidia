"""Avisos do cronômetro por Web Push (ADR 0093).

Com a tela apagada, o celular congela o JavaScript da página, e o bipe do fim do bloco só
toca quando a pessoa volta. Por isso o aviso sai do servidor: um laço (ao lado do backup,
em config/asgi.py) olha a cada poucos segundos os cronômetros ativos e decide, só pelo
estado deles, se algum aviso já é devido.

Não há fila nem tarefa agendada para cancelar: pausar, continuar, parar ou descartar mudam
o estado do cronômetro, e o aviso simplesmente deixa de ser devido (ou passa a ser outro).
Cada aviso tem uma chave ("bloco:50", "esquecido"...) guardada em Cronometro.avisos_enviados
para não sair duas vezes.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings
from django.core import signing
from django.db import close_old_connections
from django.urls import reverse
from django.utils import timezone

from . import estudo
from .estudo import FOCO_PAUSA, horas
from .models import Assinatura, Cronometro

log = logging.getLogger(__name__)

ESQUECIDO = timedelta(hours=2)   # mesmo limite do aviso amarelo da barra (Cronometro.esquecido)
PARADO = timedelta(minutes=30)   # pausado (ou em "Parar") sem salvar
ATRASO_MAX = timedelta(minutes=10)  # fim de bloco/pausa avisado com mais atraso já não ajuda
TTL = 600  # segundos que o serviço de push guarda o aviso se o aparelho estiver sem rede
ETIQUETA = "cronometro"  # um aviso novo substitui o anterior na bandeja


@dataclass
class Aviso:
    chave: str
    titulo: str
    corpo: str


def _titulo_item(c: Cronometro) -> str:
    t = c.registro.item.titulo
    return t if len(t) <= 60 else t[:59] + "…"


def aviso_devido(c: Cronometro, agora: datetime | None = None) -> Aviso | None:
    """O aviso que este cronômetro deveria mostrar agora e ainda não mostrou."""
    agora = agora or timezone.now()
    enviados = set(c.avisos_enviados.split())
    item = _titulo_item(c)
    minutos = c.segundos(agora) // 60
    candidatos: list[Aviso] = []
    if c.foco_minutos and not c.pausado:
        atraso = timedelta(seconds=c.segundos(agora) - c.foco_minutos * 60)
        if timedelta(0) <= atraso < ATRASO_MAX:
            candidatos.append(Aviso(
                f"bloco:{c.foco_minutos}", f"Bloco {c.foco_bloco} concluído",
                f"{horas(minutos)} de foco em {item}. Hora da pausa."))
    elif c.foco_minutos and c.pausado:
        atraso = agora - c.pausado_em - timedelta(minutes=FOCO_PAUSA)
        if timedelta(0) <= atraso < ATRASO_MAX:
            candidatos.append(Aviso(
                f"pausa:{c.foco_minutos}", "A pausa acabou",
                f"Hora do próximo bloco em {item}."))
    elif not c.pausado and c.segundos(agora) >= ESQUECIDO.total_seconds():
        candidatos.append(Aviso(
            "esquecido", "Ainda estudando?",
            f"O cronômetro está ligado há {horas(minutos)} em {item}. "
            "Se parou, toque aqui e ajuste os minutos."))
    if c.pausado and agora - c.pausado_em >= PARADO:
        parada = int((agora - c.pausado_em).total_seconds() // 60)
        candidatos.append(Aviso(
            f"parado:{int(c.pausado_em.timestamp())}", "Sessão ainda não salva",
            f"{horas(max(minutos, 1))} em {item}, parada há {horas(parada)}. "
            "Toque para salvar ou descartar."))
    return next((a for a in candidatos if a.chave not in enviados), None)


def _marcar(c: Cronometro, chave: str) -> bool:
    """Grava a chave como enviada, só se ninguém mexeu antes (vale com mais de um processo)."""
    chaves = [*c.avisos_enviados.split(), chave]
    while len(" ".join(chaves)) > 255:
        chaves.pop(0)
    novo = " ".join(chaves)
    feito = Cronometro.objects.filter(pk=c.pk, avisos_enviados=c.avisos_enviados).update(
        avisos_enviados=novo)
    if feito:
        c.avisos_enviados = novo
    return bool(feito)


def suprimir_pausa(usuario) -> None:
    """"Parar" no modo foco também pausa: aí "a pausa acabou" não faz sentido."""
    c = Cronometro.objects.filter(usuario=usuario).first()
    if c and c.foco_minutos:
        _marcar(c, f"pausa:{c.foco_minutos}")


# --- Notificação fixa (Android, ADR 0094) -------------------------------------
#
# Enquanto o cronômetro roda, a página mostra (ao sair do app) uma notificação silenciosa
# com o estado e dois botões. Os botões agem pelo service worker, que não tem o token CSRF:
# cada notificação leva um token assinado, válido só para aquele cronômetro.

SAL_ACAO = "tracker.avisos.acao"
TOKEN_VALIDADE = 12 * 3600
ACOES = {"pausar", "retomar", "mais_foco", "parar"}


class TokenInvalido(Exception):
    pass


def _hora(dt: datetime) -> str:
    return timezone.localtime(dt).strftime("%H:%M")


def notificacao_fixa(c: Cronometro, agora: datetime | None = None) -> dict:
    """Título, texto e botões da notificação fixa, conforme o estado do cronômetro."""
    agora = agora or timezone.now()
    item = _titulo_item(c)
    minutos = c.segundos(agora) // 60
    parar = {"action": "parar", "title": "Parar e salvar"}
    timestamp = None
    if c.foco_minutos and not c.pausado:
        restante = c.foco_minutos * 60 - c.segundos(agora)
        if restante > 0:
            titulo = f"Foco até {_hora(agora + timedelta(seconds=restante))}"
            corpo = f"Bloco {c.foco_bloco} em {item}"
            acoes = [{"action": "pausar", "title": "Pausar"}, parar]
        else:
            titulo, corpo = f"Bloco {c.foco_bloco} concluído", f"{horas(minutos)} de foco em {item}"
            acoes = [{"action": "pausar", "title": "Pausa de 5 min"}, parar]
    elif c.foco_minutos:
        fim_pausa = c.pausado_em + timedelta(minutes=FOCO_PAUSA)
        titulo = (f"Pausa até {_hora(fim_pausa)}" if fim_pausa > agora
                  else "A pausa acabou")
        corpo = f"{horas(minutos)} de foco em {item}"
        acoes = [{"action": "mais_foco", "title": "Próximo bloco"}, parar]
    elif c.pausado:
        titulo, corpo = "Cronômetro pausado", f"{horas(max(minutos, 0))} em {item}"
        acoes = [{"action": "retomar", "title": "Continuar"}, parar]
    else:
        titulo, corpo = f"Estudando {item}", "O tempo continua contando."
        acoes = [{"action": "pausar", "title": "Pausar"}, parar]
        timestamp = int(c.inicio.timestamp() * 1000)  # o Android mostra "há 40 min"
    return {"titulo": titulo, "corpo": corpo, "acoes": acoes, "etiqueta": ETIQUETA,
            "url": reverse("inicio"), "timestamp": timestamp,
            "token": signing.dumps({"u": c.usuario_id, "c": c.pk}, salt=SAL_ACAO)}


def agir_pela_notificacao(token: str, acao: str) -> dict:
    """Aplica o botão tocado e devolve a notificação seguinte (ou o resumo do fim)."""
    if acao not in ACOES:
        raise TokenInvalido("ação desconhecida")
    try:
        dados = signing.loads(token, salt=SAL_ACAO, max_age=TOKEN_VALIDADE)
    except signing.BadSignature as e:
        raise TokenInvalido("token inválido") from e
    c = Cronometro.objects.select_related("usuario").filter(
        pk=dados.get("c"), usuario_id=dados.get("u")).first()
    if not c:  # já parado ou outra sessão: o botão é de uma notificação velha
        return {"fim": "Este cronômetro já foi encerrado."}
    u = c.usuario
    if acao == "parar":
        s = estudo.parar_cronometro(u)
        if not s:
            return {"fim": "Cronômetro parado (menos de 1 minuto, nada registrado)."}
        return {"fim": f"Sessão de {horas(s.minutos)} salva em {s.registro.item.titulo}."}
    {"pausar": estudo.pausar_cronometro, "retomar": estudo.retomar_cronometro,
     "mais_foco": estudo.mais_um_bloco}[acao](u)
    return {"notificacao": notificacao_fixa(estudo.cronometro_ativo(u))}


# --- Envio ------------------------------------------------------------------


def _enviar_para(assinatura: Assinatura, dados: str) -> bool:
    from pywebpush import WebPushException, webpush

    try:
        webpush(
            subscription_info={"endpoint": assinatura.endpoint,
                               "keys": {"p256dh": assinatura.p256dh, "auth": assinatura.auth}},
            data=dados,
            vapid_private_key=settings.VAPID_PRIVADA,
            vapid_claims={"sub": settings.VAPID_CONTATO},
            ttl=TTL,
            timeout=10,
        )
        return True
    except WebPushException as e:
        status = getattr(e.response, "status_code", None)
        if status in (404, 410):  # o aparelho desistiu da assinatura
            assinatura.delete()
        else:
            log.warning("aviso não entregue (%s): %s", status, e)
    except Exception:  # noqa: BLE001 - rede fora não derruba o laço
        log.exception("falha ao enviar aviso")
    return False


def enviar(usuario_id: int, aviso: Aviso) -> int:
    """Manda o aviso para todos os aparelhos da pessoa. Devolve quantos aceitaram."""
    dados = json.dumps({"titulo": aviso.titulo, "corpo": aviso.corpo, "etiqueta": ETIQUETA,
                        "url": reverse("inicio")}, ensure_ascii=False)
    return sum(_enviar_para(a, dados) for a in Assinatura.objects.filter(usuario_id=usuario_id))


def enviar_devidos(agora: datetime | None = None) -> int:
    """Uma volta do laço: envia o que estiver devido. Devolve quantos avisos saíram."""
    agora = agora or timezone.now()
    n = 0
    com_aparelho = Assinatura.objects.values("usuario_id")
    for c in (Cronometro.objects.filter(usuario_id__in=com_aparelho)
              .select_related("registro__item")):
        aviso = aviso_devido(c, agora)
        if aviso and _marcar(c, aviso.chave):
            enviar(c.usuario_id, aviso)
            n += 1
    return n


def _volta() -> int:
    try:
        return enviar_devidos()
    finally:
        close_old_connections()


async def laco(intervalo: int = 15) -> None:
    """Roda junto com o servidor (config/asgi.py)."""
    while True:
        try:
            await asyncio.to_thread(_volta)
        except Exception:  # noqa: BLE001 - um erro não derruba o servidor
            log.exception("falha no laço de avisos")
        await asyncio.sleep(intervalo)


# --- Assinaturas ------------------------------------------------------------


class AssinaturaInvalida(ValueError):
    pass


def assinar(usuario, dados: dict, aparelho: str = "") -> Assinatura:
    try:
        endpoint = str(dados["endpoint"])
        p256dh, auth = str(dados["keys"]["p256dh"]), str(dados["keys"]["auth"])
    except (KeyError, TypeError) as e:
        raise AssinaturaInvalida("assinatura incompleta") from e
    if not endpoint.startswith("https://") or len(endpoint) > 1000:
        raise AssinaturaInvalida("endereço de push inválido")
    if not (0 < len(p256dh) <= 200 and 0 < len(auth) <= 100):
        raise AssinaturaInvalida("chaves inválidas")
    a, _ = Assinatura.objects.update_or_create(
        endpoint=endpoint,
        defaults={"usuario": usuario, "p256dh": p256dh, "auth": auth,
                  "aparelho": aparelho[:80]})
    return a


def cancelar(usuario, endpoint: str) -> bool:
    return Assinatura.objects.filter(usuario=usuario, endpoint=endpoint).delete()[0] > 0


def testar(usuario) -> int:
    return enviar(usuario.id, Aviso("teste", "Avisos ligados",
                                    "É assim que o Cotidia avisa do cronômetro."))
