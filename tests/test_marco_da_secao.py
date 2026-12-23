"""Seção com data: o marco de uma coleção (ADR 0127)."""

from datetime import date, timedelta

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse
from django.utils import timezone

from tracker import colecoes, exportar_md, portabilidade, servicos
from tracker.models import Secao, Status, Visibilidade


@pytest.fixture
def ana_com_trilha(criar_usuario):
    ana = criar_usuario("ana")
    r1, _ = servicos.adicionar(ana, DOI_TOMLIN, status=Status.CONCLUIDO)
    r2, _ = servicos.adicionar(ana, "https://x.org/cap2", titulo="Capítulo 2")
    c = colecoes.criar_colecao(ana, "Modelagem")
    return ana, c, r1, r2


def _hoje():
    return timezone.localdate()


def test_criar_secao_com_data(ana_com_trilha):
    ana, c, *_ = ana_com_trilha
    ate = _hoje() + timedelta(days=90)
    s = colecoes.criar_secao(ana, c.id, "T1", ate)
    assert s.ate == ate
    # Mesmo nome reaproveita e só dá a data se ela ainda não tinha.
    assert colecoes.criar_secao(ana, c.id, "t1", ate + timedelta(days=1)).ate == ate


def test_data_no_passado_e_recusada(ana_com_trilha):
    ana, c, *_ = ana_com_trilha
    with pytest.raises(servicos.Invalido):
        colecoes.criar_secao(ana, c.id, "T1", _hoje() - timedelta(days=1))
    s = colecoes.criar_secao(ana, c.id, "T1")
    with pytest.raises(servicos.Invalido):
        colecoes.datar_secao(ana, s.id, _hoje() - timedelta(days=1))
    assert colecoes.datar_secao(ana, s.id, _hoje()).ate == _hoje()


def test_trocar_e_tirar_data(ana_com_trilha):
    ana, c, *_ = ana_com_trilha
    s = colecoes.criar_secao(ana, c.id, "T1", _hoje() + timedelta(days=10))
    colecoes.datar_secao(ana, s.id, _hoje() + timedelta(days=20))
    assert Secao.objects.get(id=s.id).ate == _hoje() + timedelta(days=20)
    colecoes.datar_secao(ana, s.id, None)
    assert Secao.objects.get(id=s.id).ate is None


def test_outra_pessoa_nao_data_a_secao(client, ana_com_trilha, criar_usuario):
    ana, c, *_ = ana_com_trilha
    s = colecoes.criar_secao(ana, c.id, "T1")
    client.force_login(criar_usuario("bia"))
    resposta = client.post(reverse("editar_secao", args=[s.id]),
                           {"acao": "datar", "ate": (_hoje() + timedelta(days=5)).isoformat()})
    assert resposta.status_code == 404
    assert Secao.objects.get(id=s.id).ate is None


def _marco(ana, c, s):
    entradas = colecoes.entradas_visiveis(c, ana)
    grupos = colecoes.agrupar(c, entradas, True)
    return next(g for g in grupos if g.secao and g.secao.id == s.id).marco


def test_estados_do_marco(ana_com_trilha):
    ana, c, r1, r2 = ana_com_trilha
    s = colecoes.criar_secao(ana, c.id, "T1", _hoje() + timedelta(days=30))
    colecoes.adicionar_a_colecao(ana, c.id, r1.id, secao_id=s.id)
    colecoes.adicionar_a_colecao(ana, c.id, r2.id, secao_id=s.id)
    m = _marco(ana, c, s)
    assert (m.estado, m.quando) == ("aberto", "daqui a 4 semanas")
    # Data que passou com item faltando.
    Secao.objects.filter(id=s.id).update(ate=_hoje() - timedelta(days=3))
    s.refresh_from_db()
    assert _marco(ana, c, s).estado == "passou"
    # Tudo concluído: cumprida, mesmo com a data passada.
    r2.status = Status.CONCLUIDO
    r2.save()
    assert _marco(ana, c, s).estado == "cumprido"


def test_quando_em_dias_perto_da_data():
    hoje = date(2027, 1, 4)
    for dias, texto in [(0, "hoje"), (1, "amanhã"), (9, "daqui a 9 dias"),
                        (13, "daqui a 13 dias"), (14, "daqui a 2 semanas")]:
        assert colecoes.Marco(hoje + timedelta(days=dias), "aberto", dias).quando == texto


def test_pagina_mostra_o_marco(client, ana_com_trilha):
    ana, c, r1, r2 = ana_com_trilha
    ate = _hoje() + timedelta(days=30)
    s = colecoes.criar_secao(ana, c.id, "T1", ate)
    colecoes.adicionar_a_colecao(ana, c.id, r2.id, secao_id=s.id)
    client.force_login(ana)
    html = client.get(reverse("colecao", args=[c.id])).content.decode()
    esperado = (f'Até <strong class="tinta">{ate:%d/%m/%Y}</strong>, daqui a 4 semanas. '
                "Falta 1 item.")
    assert esperado in html
    assert 'value="datar"' in html and "Tirar data" in html


def test_data_passada_so_o_dono_ve(client, ana_com_trilha):
    ana, c, r1, r2 = ana_com_trilha
    c.visibilidade = Visibilidade.PUBLICO
    c.save()
    r2.visibilidade = Visibilidade.PUBLICO
    r2.save()
    s = colecoes.criar_secao(ana, c.id, "T1")
    colecoes.adicionar_a_colecao(ana, c.id, r2.id, secao_id=s.id)
    Secao.objects.filter(id=s.id).update(ate=_hoje() - timedelta(days=2))
    client.force_login(ana)
    html = client.get(reverse("colecao", args=[c.id])).content.decode()
    assert "Marcar nova data" in html and f"?secao={s.id}#secao-{s.id}" in html
    html = client.get(reverse("colecao", args=[c.id]) + f"?secao={s.id}").content.decode()
    assert f'id="ate-{s.id}"' in html and "autofocus" in html
    client.logout()
    html = client.get(reverse("colecao", args=[c.id])).content.decode()
    assert "Era até" not in html


def test_formulario_da_secao(client, ana_com_trilha):
    ana, c, *_ = ana_com_trilha
    client.force_login(ana)
    ate = _hoje() + timedelta(days=7)
    client.post(reverse("criar_secao", args=[c.id]), {"nome": "T1", "ate": ate.isoformat()})
    s = c.secoes.get()
    assert s.ate == ate
    client.post(reverse("editar_secao", args=[s.id]), {"acao": "datar", "ate": "não é data"})
    assert Secao.objects.get(id=s.id).ate == ate
    client.post(reverse("editar_secao", args=[s.id]), {"acao": "tirar_data"})
    assert Secao.objects.get(id=s.id).ate is None
    client.post(reverse("criar_secao", args=[c.id]), {"nome": "T2", "ate": ""})
    assert c.secoes.get(nome="T2").ate is None


def test_exportar_e_importar_levam_a_data(ana_com_trilha, criar_usuario):
    ana, c, r1, _ = ana_com_trilha
    ate = _hoje() + timedelta(days=60)
    s = colecoes.criar_secao(ana, c.id, "T1", ate)
    colecoes.adicionar_a_colecao(ana, c.id, r1.id, secao_id=s.id)
    dados = portabilidade.exportar(ana)
    assert dados["colecoes"][0]["secoes"][0]["ate"] == ate.isoformat()
    caio = criar_usuario("caio")
    portabilidade.importar(caio, dados)
    assert Secao.objects.get(colecao__usuario=caio, nome="T1").ate == ate
    # Arquivo antigo, sem "ate", continua valendo.
    del dados["colecoes"][0]["secoes"][0]["ate"]
    dani = criar_usuario("dani")
    portabilidade.importar(dani, dados)
    assert Secao.objects.get(colecao__usuario=dani, nome="T1").ate is None


def test_markdown_da_colecao_tem_a_data(ana_com_trilha):
    ana, c, r1, _ = ana_com_trilha
    ate = _hoje() + timedelta(days=60)
    s = colecoes.criar_secao(ana, c.id, "T1", ate)
    colecoes.adicionar_a_colecao(ana, c.id, r1.id, secao_id=s.id)
    md = exportar_md.colecao_markdown(c, ana)
    assert f"## T1\n\n*Até {ate:%d/%m/%Y}*" in md
