"""A regra que sustenta o produto: registro privado nunca aparece para outra pessoa."""

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import servicos
from tracker.models import Visibilidade

NOTA_SECRETA = "anotação privada da ana"


@pytest.fixture
def cenario(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    privado, _ = servicos.adicionar(ana, DOI_TOMLIN)
    servicos.atualizar_registro(ana, privado.id, notas=NOTA_SECRETA)
    servicos.seguir(bia, "ana")
    return ana, bia, privado


def test_outra_pessoa_recebe_404_no_registro_privado(client, cenario):
    _, bia, privado = cenario
    client.force_login(bia)
    assert client.get(reverse("editar_registro", args=[privado.id])).status_code == 404
    r = client.post(reverse("editar_registro", args=[privado.id]), {"status": "concluido"})
    assert r.status_code == 404
    assert client.post(reverse("remover_registro", args=[privado.id])).status_code == 404
    privado.refresh_from_db()
    assert privado.notas == NOTA_SECRETA


def test_privado_nao_aparece_em_perfil_feed_nem_item(client, cenario):
    _, bia, privado = cenario
    client.force_login(bia)
    for url in [
        reverse("perfil", args=["ana"]),
        reverse("feed"),
        reverse("item", args=[privado.item_id]),
    ]:
        assert NOTA_SECRETA not in client.get(url).content.decode(), url


def test_ao_tornar_publico_aparece_no_feed_sem_a_nota(client, cenario):
    ana, bia, privado = cenario
    servicos.atualizar_registro(ana, privado.id, visibilidade=Visibilidade.PUBLICO)
    client.force_login(bia)
    html = client.get(reverse("feed")).content.decode()
    assert privado.item.titulo in html
    assert NOTA_SECRETA not in html  # a nota é sempre privada (ADR 0105)


def test_paginas_escapam_html(client, criar_usuario):
    ana = criar_usuario("ana")
    servicos.adicionar(ana, titulo="<script>alert(1)</script>", visibilidade=Visibilidade.PUBLICO)
    client.force_login(ana)
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_paginas_pessoais_exigem_login(client):
    for nome in ["meus_itens", "feed"]:
        r = client.get(reverse(nome))
        assert r.status_code == 302 and reverse("entrar") in r.url


def test_nao_segue_a_si_mesmo(criar_usuario):
    ana = criar_usuario("ana")
    with pytest.raises(servicos.Invalido):
        servicos.seguir(ana, "ana")


def test_confirmacao_de_remover_alheio_da_404(client, logado, criar_usuario):
    from tracker.models import Item, Registro

    dono = criar_usuario("dono")
    r = Registro.objects.create(usuario=dono,
                                 item=Item.objects.create(titulo="Secreto", criado_por=dono))
    logado("intrusa")
    assert client.get(reverse("remover_registro", args=[r.id])).status_code == 404
    assert client.post(reverse("remover_registro", args=[r.id]),
                       {"confirmar": "1"}).status_code == 404
    assert Registro.objects.filter(id=r.id).exists()
