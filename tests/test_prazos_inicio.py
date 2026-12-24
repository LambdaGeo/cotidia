"""Prazos no Início: as seções com data num bloco recolhido (adendo à ADR 0127)."""

from datetime import timedelta

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse
from django.utils import timezone

from tracker import colecoes, servicos
from tracker.models import Registro, Secao, Status


def _hoje():
    return timezone.localdate()


@pytest.fixture
def ana(criar_usuario):
    a = criar_usuario("ana")
    feito, _ = servicos.adicionar(a, DOI_TOMLIN, status=Status.CONCLUIDO)
    falta, _ = servicos.adicionar(a, "https://x.org/cap2", titulo="Capítulo 2")
    c = colecoes.criar_colecao(a, "Modelagem")
    return a, c, feito, falta


def _secao(dono, c, nome, dias, *registros):
    """Seção com data (no passado também, como fica quando o tempo passa). Cada registro
    de exemplo vira um item novo, com o mesmo status, para caber em várias seções."""
    s = colecoes.criar_secao(dono, c.id, nome)
    Secao.objects.filter(id=s.id).update(ate=_hoje() + timedelta(days=dias))
    for r in registros:
        novo, _ = servicos.adicionar(dono, f"https://x.org/{nome}/{r.id}",
                                     titulo=f"{nome} {r.id}", status=r.status)
        colecoes.adicionar_a_colecao(dono, c.id, novo.id, secao_id=s.id)
    return s


def test_sem_secao_com_data_nao_ha_bloco(client, ana):
    a, c, feito, _ = ana
    colecoes.criar_secao(a, c.id, "Sem data")
    assert colecoes.prazos_do_inicio(a) is None
    client.force_login(a)
    assert 'id="prazos"' not in client.get(reverse("inicio")).content.decode()


def test_ordem_estados_e_conta(ana):
    a, c, feito, falta = ana
    _secao(a, c, "T2", 190, falta)
    _secao(a, c, "Base", 8, feito)
    _secao(a, c, "Dezembro", -3, falta)
    _secao(a, c, "Antiga", -10, feito)  # cumprida e a data passou: sai
    p = colecoes.prazos_do_inicio(a)
    assert [z.secao.nome for z in p.linhas] == ["Base", "T2"]
    assert [z.marco.estado for z in p.linhas] == ["cumprido", "aberto"]
    assert [z.secao.nome for z in p.passaram] == ["Dezembro"]
    assert p.proximo.secao.nome == "T2" and not p.perto
    assert p.linhas[1].progresso.faltam == 1


def test_arquivado_nao_conta(ana):
    a, c, feito, falta = ana
    s = _secao(a, c, "T1", 30, feito, falta)
    Registro.objects.filter(entradas__secao=s).exclude(status=Status.CONCLUIDO).update(arquivado=True)
    z = colecoes.prazos_do_inicio(a).linhas[0]
    assert z.marco.estado == "cumprido" and z.progresso.total == 1


def test_no_maximo_cinco_linhas(ana):
    a, c, _, falta = ana
    for k in range(7):
        _secao(a, c, f"S{k}", 10 + k, falta)
    p = colecoes.prazos_do_inicio(a)
    assert len(p.linhas) == 5 and p.mais == 2 and p.total == 7


def test_bloco_fechado_no_inicio(client, ana):
    a, c, _, falta = ana
    s = _secao(a, c, "T1: um capítulo por semana", 98, falta)
    d = _secao(a, c, "Dezembro", -3, falta)
    client.force_login(a)
    html = client.get(reverse("inicio")).content.decode()
    assert '<details class="prazos-inicio" id="prazos">' in html  # começa fechado
    assert "1 prazo · próximo em 14 semanas · 1 para remarcar" in html
    assert f'/colecoes/{c.id}/#secao-{s.id}' in html
    assert f'?secao={d.id}#secao-{d.id}">Marcar nova data' in html


def test_perto_diz_qual_e(client, ana):
    a, c, _, falta = ana
    _secao(a, c, "Base", 1, falta)
    _secao(a, c, "T2", 60, falta)
    client.force_login(a)
    html = client.get(reverse("inicio")).content.decode()
    assert "Base, até amanhã</strong> · falta 1 · mais 1" in html


def test_so_as_colecoes_da_pessoa(client, ana, criar_usuario):
    a, c, _, falta = ana
    _secao(a, c, "T1", 10, falta)
    bia = criar_usuario("bia")
    assert colecoes.prazos_do_inicio(bia) is None
    client.force_login(bia)
    assert "prazos-inicio" not in client.get(reverse("inicio")).content.decode()
