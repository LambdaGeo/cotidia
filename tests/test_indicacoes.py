"""Indicar um item a um amigo (ADR 0111)."""

from datetime import timedelta

import pytest
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from tracker import indicacoes, servicos
from tracker.models import Indicacao, Registro, Status, Visibilidade


@pytest.fixture
def amigos(criar_usuario):
    ana, bia, caio = criar_usuario("ana"), criar_usuario("bia"), criar_usuario("caio")
    for a, b in [(ana, bia), (bia, ana), (ana, caio), (caio, ana)]:
        servicos.seguir(a, b.username)
    return ana, bia, caio


def _livro(u, titulo="Mítico homem-mês", visibilidade=Visibilidade.PRIVADO):
    r, _ = servicos.adicionar(u, "", titulo=titulo, tipo="livro")
    r.visibilidade = visibilidade
    r.save()
    return r


def test_so_amigos_mutuos_uma_vez_por_item(amigos, criar_usuario):
    ana, bia, caio = amigos
    davi = criar_usuario("davi")
    servicos.seguir(ana, "davi")  # só um sentido
    r = _livro(ana)
    with pytest.raises(servicos.Invalido):
        indicacoes.indicar(ana, r.id, ["davi"])
    with pytest.raises(servicos.Invalido):
        indicacoes.indicar(ana, r.id, [])
    assert indicacoes.indicar(ana, r.id, ["bia", "caio", "davi"]) == 2
    assert indicacoes.indicar(ana, r.id, ["bia"]) == 0  # já recebeu: pulado em silêncio
    assert Indicacao.objects.count() == 2
    assert davi is not None


def test_so_indica_item_proprio(amigos):
    ana, bia, _ = amigos
    r_bia = _livro(bia)
    with pytest.raises(servicos.NaoEncontrado):
        indicacoes.indicar(ana, r_bia.id, ["bia"])


def test_limite_por_dia(amigos, monkeypatch):
    ana, *_ = amigos
    monkeypatch.setattr(indicacoes, "LIMITE_DIA", 3)
    for i in range(3):
        indicacoes.indicar(ana, _livro(ana, f"Livro {i}").id, ["bia"])
    with pytest.raises(servicos.Invalido):
        indicacoes.indicar(ana, _livro(ana, "Livro 4").id, ["bia"])


def test_quero_estudar_dispensar_e_validade(amigos):
    ana, bia, _ = amigos
    r1, r2, r3 = _livro(ana, "Um"), _livro(ana, "Dois"), _livro(ana, "Três")
    for r in (r1, r2, r3):
        indicacoes.indicar(ana, r.id, ["bia"])
    assert indicacoes.n_novas(bia) == 3
    i1, i2, i3 = (Indicacao.objects.get(item=r.item) for r in (r1, r2, r3))
    meu = indicacoes.responder(bia, i1.id, quero=True)
    assert meu.status == Status.QUERO_ESTUDAR and meu.usuario == bia
    assert indicacoes.responder(bia, i2.id, quero=False) is None
    assert not Registro.objects.filter(usuario=bia, item=r2.item).exists()
    Indicacao.objects.filter(id=i3.id).update(criada_em=timezone.now() - timedelta(days=31))
    assert indicacoes.n_novas(bia) == 0
    with pytest.raises(servicos.NaoEncontrado):
        indicacoes.responder(bia, i1.id, quero=False)  # já respondida
    with pytest.raises(servicos.NaoEncontrado):
        indicacoes.responder(ana, i3.id, quero=True)  # não é para ela


def test_deixar_de_seguir_esconde(amigos):
    ana, bia, _ = amigos
    indicacoes.indicar(ana, _livro(ana).id, ["bia"])
    servicos.deixar_de_seguir(bia, "ana")
    assert indicacoes.n_novas(bia) == 0


def test_item_privado_fica_visivel_so_para_quem_recebeu(amigos, client):
    ana, bia, caio = amigos
    r = _livro(ana)  # só existe no registro privado da Ana
    with pytest.raises(servicos.NaoEncontrado):
        servicos.item_visivel(bia, r.item_id)
    indicacoes.indicar(ana, r.id, ["bia"])
    assert servicos.item_visivel(bia, r.item_id) == r.item
    with pytest.raises(servicos.NaoEncontrado):
        servicos.item_visivel(caio, r.item_id)
    client.force_login(bia)
    assert client.get(reverse("item", args=[r.item_id])).status_code == 200


def test_telas_e_quem_indica_nao_ve_resposta(amigos, client):
    ana, bia, _ = amigos
    r = _livro(ana)
    tenho = _livro(ana, "Já tenho")
    servicos.registrar_item(bia, tenho.item_id, status=Status.ESTUDANDO)
    client.force_login(ana)
    item = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Indicar a um amigo" in item
    pagina = client.get(reverse("indicar", args=[r.id])).content.decode()
    assert 'value="bia"' in pagina and 'value="caio"' in pagina
    client.post(reverse("indicar", args=[r.id]), {"amigos": ["bia"]})
    client.post(reverse("indicar", args=[tenho.id]), {"amigos": ["bia"]})
    assert "Já indicado em" in client.get(reverse("indicar", args=[r.id])).content.decode()

    client.force_login(bia)
    inicio = client.get(reverse("inicio")).content.decode()
    assert "Indicado para você" in inicio and "Mítico homem-mês" in inicio
    assert 'class="selo-nav"' in inicio
    feed = client.get(reverse("feed")).content.decode()
    assert "Já está na sua biblioteca" in feed and "Ok, tirar daqui" in feed
    ind = Indicacao.objects.get(para=bia, item=r.item)
    client.post(reverse("responder_indicacao", args=[ind.id]), {"quero": "1"})
    assert Registro.objects.filter(usuario=bia, item=r.item).exists()

    # Quem indicou não vê resposta em lugar nenhum
    client.force_login(ana)
    for url in (reverse("indicar", args=[r.id]), reverse("feed"), reverse("inicio")):
        html = client.get(url).content.decode()
        assert "Quis estudar" not in html and "Já está na sua biblioteca" not in html


@override_settings(RECURSOS={"social": False, "cadastro": True, "avisos": False})
def test_sem_recurso_social_nao_aparece(amigos, client):
    ana, *_ = amigos
    r = _livro(ana)
    client.force_login(ana)
    assert "Indicar a um amigo" not in client.get(
        reverse("editar_registro", args=[r.id])).content.decode()
    assert client.get(reverse("indicar", args=[r.id])).status_code == 404
