"""Posse dos dados de um item do catálogo (ADR 0086)."""
from django.contrib.auth import get_user_model

from tracker import servicos
from tracker.models import Item


def _dois_com_o_mesmo_item(criar_usuario):
    ana, bia, caio = criar_usuario("ana"), criar_usuario("bia"), criar_usuario("caio")
    r_ana, _ = servicos.adicionar(ana, "", titulo="Mythical Man-Month", tipo="livro")
    item = r_ana.item
    servicos.registrar_item(bia, item.id)
    servicos.registrar_item(caio, item.id)
    return ana, bia, caio, r_ana, item


def test_dono_edita_e_os_outros_nao(criar_usuario):
    ana, bia, _, _, item = _dois_com_o_mesmo_item(criar_usuario)
    assert servicos.pode_editar_item(ana, item)
    assert not servicos.pode_editar_item(bia, item)


def test_remover_passa_a_posse_para_quem_registrou_antes(criar_usuario):
    ana, bia, caio, r_ana, item = _dois_com_o_mesmo_item(criar_usuario)
    servicos.remover_registro(ana, r_ana.id)
    item.refresh_from_db()
    assert item.criado_por == bia
    assert not servicos.pode_editar_item(ana, item)
    assert servicos.pode_editar_item(bia, item) and not servicos.pode_editar_item(caio, item)


def test_ex_dono_nao_ve_o_link_na_pagina_publica(client, criar_usuario):
    ana, bia, _, r_ana, item = _dois_com_o_mesmo_item(criar_usuario)
    servicos.remover_registro(ana, r_ana.id)
    client.force_login(ana)
    # Bia e Caio têm o item em privado: para Ana, ele nem aparece mais (ADR 0096).
    assert client.get(f"/item/{item.id}/").status_code == 404
    assert client.get(f"/item/{item.id}/editar/").status_code == 404
    client.force_login(bia)
    assert "Atualizar dados" in client.get(f"/item/{item.id}/").content.decode()


def test_apagar_o_dono_nao_trava_e_quem_tem_ha_mais_tempo_edita(criar_usuario):
    ana, bia, _, _, item = _dois_com_o_mesmo_item(criar_usuario)
    get_user_model().objects.filter(id=ana.id).delete()
    item = Item.objects.get(id=item.id)
    assert item.criado_por is None
    assert servicos.pode_editar_item(bia, item)


def test_ultimo_a_remover_mantem_a_posse_mas_ninguem_edita(criar_usuario):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Sozinho", tipo="livro")
    servicos.remover_registro(ana, r.id)
    item = Item.objects.get(id=r.item_id)
    assert item.criado_por == ana and not servicos.pode_editar_item(ana, item)
