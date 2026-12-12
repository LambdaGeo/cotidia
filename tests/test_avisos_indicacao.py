"""Avisos de indicação e riscos do push (ADR 0112)."""

import json
from datetime import datetime, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from tracker import avisos, indicacoes, servicos
from tracker.models import Assinatura, Indicacao, Perfil

RECURSOS = {"social": True, "cadastro": True, "login": True, "desktop": False, "avisos": True}


def _dia(hora: int) -> datetime:
    """Hoje, numa hora local fixa (o silêncio é das 22h às 7h)."""
    return timezone.localtime().replace(hour=hora, minute=0, second=0, microsecond=0)


@pytest.fixture
def enviados(monkeypatch):
    lista = []
    monkeypatch.setattr(avisos, "_enviar_para", lambda a, dados: lista.append(
        (a.usuario_id, json.loads(dados))) or True)
    return lista


@pytest.fixture
def trio(criar_usuario):
    ana, bia, caio = (criar_usuario(n) for n in ("ana", "bia", "caio"))
    for a, b in [(ana, bia), (bia, ana), (ana, caio), (caio, ana)]:
        servicos.seguir(a, b.username)
    for i, u in enumerate((ana, bia, caio)):
        Assinatura.objects.create(usuario=u, endpoint=f"https://fcm.googleapis.com/fcm/send/{i}",
                                  p256dh="x", auth="y")
    return ana, bia, caio


def _livro(u, titulo):
    r, _ = servicos.adicionar(u, "", titulo=titulo, tipo="livro")
    return r


def _criar_em(hora):
    Indicacao.objects.update(criada_em=_dia(hora))


def test_aviso_de_indicacao_agrupa_por_quem_indicou(trio, enviados):
    ana, bia, caio = trio
    for t in ("Um", "Dois", "Três"):
        indicacoes.indicar(ana, _livro(ana, t).id, ["bia"])
    indicacoes.indicar(ana, _livro(ana, "Quatro").id, ["caio"])
    _criar_em(9)
    assert avisos.enviar_indicacoes(_dia(10)) == 2
    por_quem = {uid: d for uid, d in enviados}
    assert por_quem[bia.id]["titulo"] == "Ana indicou 3 itens"
    assert por_quem[bia.id]["corpo"] == "Um, Dois e mais 1. Toque para ver."
    assert por_quem[bia.id]["url"] == "/amigos/#indicacoes"
    assert por_quem[caio.id]["titulo"] == "Ana indicou um item"
    assert avisos.enviar_indicacoes(_dia(10)) == 0  # uma vez só


def test_silencio_a_noite_e_sai_de_manha(trio, enviados):
    ana, *_ = trio
    indicacoes.indicar(ana, _livro(ana, "Um").id, ["bia"])
    _criar_em(21)
    assert avisos.enviar_indicacoes(_dia(23)) == 0
    assert avisos.enviar_indicacoes(_dia(23) + timedelta(hours=8)) == 1  # 7h do dia seguinte


def test_preferencia_desligada_e_antigas_nao_avisam(trio, enviados):
    ana, bia, caio = trio
    Perfil.objects.update_or_create(usuario=bia, defaults={"avisar_indicacoes": False})
    indicacoes.indicar(ana, _livro(ana, "Um").id, ["bia", "caio"])
    Indicacao.objects.filter(para=caio).update(criada_em=_dia(10) - timedelta(days=2))
    Indicacao.objects.filter(para=bia).update(criada_em=_dia(9))
    assert avisos.enviar_indicacoes(_dia(10)) == 0


def test_deixou_de_seguir_nao_avisa(trio, enviados):
    ana, bia, _ = trio
    indicacoes.indicar(ana, _livro(ana, "Um").id, ["bia"])
    _criar_em(9)
    servicos.deixar_de_seguir(bia, "ana")
    assert avisos.enviar_indicacoes(_dia(10)) == 0


def test_retorno_so_quando_quis_estudar(trio, enviados, client):
    ana, bia, caio = trio
    indicacoes.indicar(ana, _livro(ana, "Um").id, ["bia", "caio"])
    Indicacao.objects.update(avisada_em=_dia(9))  # o aviso a quem recebeu já saiu
    i_bia, i_caio = (Indicacao.objects.get(para=u) for u in (bia, caio))
    indicacoes.responder(bia, i_bia.id, quero=True)
    indicacoes.responder(caio, i_caio.id, quero=False)
    Indicacao.objects.update(respondida_em=_dia(9))
    assert avisos.enviar_indicacoes(_dia(10)) == 1
    assert enviados == [(ana.id, {"titulo": "Bia quis estudar sua indicação", "corpo": "Um",
                                  "etiqueta": f"retorno-{bia.id}", "url": "/"})]
    Indicacao.objects.update(respondida_em=timezone.now())
    client.force_login(ana)
    inicio = client.get(reverse("inicio")).content.decode()
    assert "quis estudar" in inicio and "Caio" not in inicio.split("Com amigos")[1][:400]
    assert indicacoes.n_selo(ana) == 1
    client.post(reverse("retorno_visto", args=[i_bia.id]))
    assert indicacoes.n_selo(ana) == 0
    assert "que você indicou" not in client.get(reverse("inicio")).content.decode()
    assert client.post(reverse("retorno_visto", args=[i_caio.id])).status_code == 404


def test_cartao_avisa_que_quem_indicou_fica_sabendo(trio, client):
    ana, bia, _ = trio
    indicacoes.indicar(ana, _livro(ana, "Um").id, ["bia"])
    client.force_login(bia)
    assert "Se você quiser estudar, Ana fica sabendo" in client.get(
        reverse("feed")).content.decode()


def test_escolhas_em_minha_conta(settings, trio, client, enviados):
    settings.RECURSOS = RECURSOS
    ana, *_ = trio
    client.force_login(ana)
    assert "Indicações" in client.get(reverse("conta")).content.decode()
    client.post(reverse("avisos_escolhas"), {"indicacoes": "1"})  # cronômetro desligado
    p = Perfil.objects.get(usuario=ana)
    assert not p.avisar_cronometro and p.avisar_indicacoes
    r = _livro(ana, "Um")
    from tracker import estudo
    t0 = timezone.now()
    estudo.iniciar_cronometro(ana, r.id, agora=t0, foco=True)
    assert avisos.enviar_devidos(t0 + timedelta(minutes=25, seconds=1)) == 0


# --- Riscos do push ------------------------------------------------------------------


@pytest.mark.parametrize("url,ok", [
    ("https://fcm.googleapis.com/fcm/send/abc", True),
    ("https://web.push.apple.com/QK7", True),
    ("https://updates.push.services.mozilla.com/wpush/v2/x", True),
    ("https://wns2-par02p.notify.windows.com/w/?token=x", True),
    ("https://127.0.0.1/", False),
    ("https://metadata.google.internal/", False),
    ("https://fcm.googleapis.com.mal.exemplo/x", False),
    ("https://fcm.googleapis.com:8443/x", False),
    ("https://x@fcm.googleapis.com/x", False),
    ("http://fcm.googleapis.com/x", False),
])
def test_so_servicos_de_push_conhecidos(url, ok):
    assert avisos.endpoint_conhecido(url) is ok


def test_aparelho_de_outra_conta_so_muda_com_as_mesmas_chaves(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    dados = {"endpoint": "https://fcm.googleapis.com/fcm/send/abc",
             "keys": {"p256dh": "chave", "auth": "segredo"}}
    avisos.assinar(ana, dados)
    with pytest.raises(avisos.AssinaturaInvalida):
        avisos.assinar(bia, {**dados, "keys": {"p256dh": "outra", "auth": "outro"}})
    assert Assinatura.objects.get().usuario == ana
    avisos.assinar(bia, dados)  # mesmo navegador, outra pessoa logada
    assert Assinatura.objects.get().usuario == bia


def test_assinatura_antiga_com_endereco_desconhecido_nao_recebe(criar_usuario, monkeypatch):
    import requests

    chamadas = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: chamadas.append(a))
    u = criar_usuario("ana")
    Assinatura.objects.create(usuario=u, endpoint="https://10.0.0.1/x", p256dh="x", auth="y")
    assert avisos.enviar(u.id, avisos.Aviso("t", "t", "t")) == 0 and not chamadas
