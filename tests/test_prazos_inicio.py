"""Prazos no Início: as seções com data num bloco recolhido (adendo à ADR 0127) e, desde a
ADR 0129, os itens com "Quero terminar até"."""

from datetime import timedelta

import pytest
from conftest import DOI_TOMLIN, SENHA
from django.urls import reverse
from django.utils import timezone

from tracker import colecoes, servicos
from tracker.models import Registro, Secao, Status, Visibilidade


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
    assert len(p.linhas) == 5 and len(p.mais) == 2 and p.total == 7 and p.mais_nas_colecoes


def test_bloco_fechado_no_inicio(client, ana):
    a, c, _, falta = ana
    s = _secao(a, c, "T1: um capítulo por semana", 98, falta)
    d = _secao(a, c, "Dezembro", -3, falta)
    client.force_login(a)
    html = client.get(reverse("inicio")).content.decode()
    assert '<details class="prazos-inicio" id="prazos">' in html  # começa fechado
    assert "1 prazo, o próximo em 14 semanas. 1 para remarcar." in html
    assert f'/colecoes/{c.id}/#secao-{s.id}' in html
    assert f'?secao={d.id}#secao-{d.id}">Marcar nova data' in html


def test_perto_diz_qual_e(client, ana):
    a, c, _, falta = ana
    _secao(a, c, "Base", 1, falta)
    _secao(a, c, "T2", 60, falta)
    client.force_login(a)
    html = client.get(reverse("inicio")).content.decode()
    assert "Base, até amanhã</strong>, falta 1 item. Mais 1 prazo." in html


def test_so_as_colecoes_da_pessoa(client, ana, criar_usuario):
    a, c, _, falta = ana
    _secao(a, c, "T1", 10, falta)
    bia = criar_usuario("bia")
    assert colecoes.prazos_do_inicio(bia) is None
    client.force_login(bia)
    assert "prazos-inicio" not in client.get(reverse("inicio")).content.decode()


# --- Itens com "Quero terminar até" (ADR 0129) ---------------------------------


def _prazo(registro, dias):
    """Prazo no passado também, como fica quando o tempo passa (o serviço recusa salvar)."""
    Registro.objects.filter(id=registro.id).update(terminar_ate=_hoje() + timedelta(days=dias))


def _item(dono, titulo, dias, status=Status.ESTUDANDO, producao=False, **kw):
    r, _ = servicos.adicionar(dono, f"https://x.org/{titulo}", titulo=titulo, status=status, **kw)
    Registro.objects.filter(id=r.id).update(producao=producao)
    _prazo(r, dias)
    return r


def test_itens_e_secoes_juntos_pela_data(ana):
    a, c, feito, falta = ana
    _secao(a, c, "T2", 40, falta)
    _item(a, "Livro do tlDR", 10)
    _item(a, "Mesmo dia da seção", 40)
    _item(a, "Lido antes", 5, status=Status.CONCLUIDO)
    _item(a, "Lido e passou", -2, status=Status.CONCLUIDO)  # sai
    _item(a, "Atrasado", -4)
    arquivado = _item(a, "Arquivado", 3)
    Registro.objects.filter(id=arquivado.id).update(arquivado=True)
    p = colecoes.prazos_do_inicio(a)
    assert [z.nome for z in p.linhas] == ["Lido antes", "Livro do tlDR", "T2", "Mesmo dia da seção"]
    assert [z.marco.estado for z in p.linhas] == ["cumprido", "aberto", "aberto", "aberto"]
    assert p.proximo.nome == "Livro do tlDR" and p.perto
    assert [z.nome for z in p.passaram] == ["Atrasado"]


def test_so_itens_sem_colecao(client, ana):
    a, c, _, _ = ana
    r = _item(a, "Pitch de 3 minutos", 30, tipo="curso")
    Registro.objects.filter(id=r.id).update(total=100, posicao=40)
    client.force_login(a)
    html = client.get(reverse("inicio")).content.decode()
    assert "1 prazo, o próximo em 4 semanas." in html
    assert f'/meus/{r.id}/"' in html and "Curso · até" in html and "· 40%" in html


def test_item_perto_e_para_remarcar(client, ana):
    a, c, _, _ = ana
    _item(a, "Capítulo 3 do livro", 1, producao=True)
    atrasado = _item(a, "Leitura atrasada", -3)
    client.force_login(a)
    html = client.get(reverse("inicio")).content.decode()
    assert "Capítulo 3 do livro, até amanhã</strong>. 1 para remarcar." in html
    assert "Produzindo · até amanhã" in html
    assert f'/meus/{atrasado.id}/#datas">Marcar nova data' in html


def test_mais_com_item_nao_aponta_para_colecoes(client, ana):
    a, c, _, falta = ana
    for k in range(5):
        _secao(a, c, f"S{k}", 10 + k, falta)
    _item(a, "Depois de tudo", 60)
    p = colecoes.prazos_do_inicio(a)
    assert len(p.mais) == 1 and not p.mais_nas_colecoes
    client.force_login(a)
    html = client.get(reverse("inicio")).content.decode()
    assert "E mais 1 depois destes." in html and "nas coleções ›" not in html


def _detalhes(registro, **mudar):
    """O envio do salvamento automático da página do item, com Detalhes junto."""
    dados = {"status": registro.status, "avaliacao": "", "visibilidade": registro.visibilidade,
             "notas": registro.notas, "iniciado_em": "", "concluido_em": "",
             "terminar_ate": registro.terminar_ate.isoformat() if registro.terminar_ate else "",
             "producao_no_envio": "1"}
    dados.update(mudar)
    return dados


def test_prazo_em_detalhes_para_qualquer_item(client, ana):
    a, _, _, falta = ana
    url = reverse("editar_registro", args=[falta.id])
    client.force_login(a)
    html = client.get(url).content.decode()
    assert 'id="datas"' in html and "Quero terminar até" in html
    assert f'min="{_hoje().isoformat()}"' in html
    data = _hoje() + timedelta(days=20)
    r = client.post(url, _detalhes(falta, terminar_ate=data.isoformat()),
                    HTTP_X_SALVAMENTO="automatico")
    assert r.json() == {"ok": True}
    falta.refresh_from_db()
    assert falta.terminar_ate == data
    assert f"· até {data:%d/%m}" in client.get(url).content.decode()  # no resumo de Datas
    # Sem o campo no envio (ex.: só as notas), o prazo fica; vazio tira.
    client.post(url, {"status": falta.status, "avaliacao": "", "visibilidade": "privado",
                      "notas": "x"})
    falta.refresh_from_db()
    assert falta.terminar_ate == data
    client.post(url, _detalhes(falta, terminar_ate=""))
    falta.refresh_from_db()
    assert falta.terminar_ate is None


def test_prazo_que_passou_nao_trava_o_salvamento(client, ana):
    a, _, _, falta = ana
    _prazo(falta, -3)
    falta.refresh_from_db()
    url = reverse("editar_registro", args=[falta.id])
    client.force_login(a)
    html = client.get(url).content.decode()
    assert 'name="terminar_ate"' in html and f'min="{_hoje().isoformat()}"' not in html
    r = client.post(url, _detalhes(falta, notas="nota nova"), HTTP_X_SALVAMENTO="automatico")
    assert r.json() == {"ok": True}
    falta.refresh_from_db()
    assert falta.notas == "nota nova" and falta.terminar_ate == _hoje() - timedelta(days=3)
    # mudar para outra data no passado continua recusado
    r = client.post(url, _detalhes(falta, terminar_ate=(_hoje() - timedelta(days=1)).isoformat()),
                    HTTP_X_SALVAMENTO="automatico")
    assert r.status_code == 400 and "passado" in r.json()["erro"]


def test_estudo_tem_atalho_para_o_prazo(client, ana):
    a, _, _, falta = ana
    Registro.objects.filter(id=falta.id).update(total=200, posicao=20)
    client.force_login(a)
    html = client.get(reverse("editar_registro", args=[falta.id])).content.decode()
    assert ('Prazo: <strong>nenhum</strong> <a class="link-falso" href="#datas" '
            'data-abrir-alvo>Definir</a>') in html


def test_prazo_do_item_so_o_dono_ve(client, ana, criar_usuario):
    a, _, _, _ = ana
    r = _item(a, "Livro público com prazo", 12, visibilidade=Visibilidade.PUBLICO)
    r.refresh_from_db()
    data = f"{r.terminar_ate:%d/%m}"
    bia = criar_usuario("bia")
    assert colecoes.prazos_do_inicio(bia) is None
    paginas = [reverse("perfil", args=["ana"]), reverse("item", args=[r.item_id])]
    for quem in ("bia", None):
        client.logout()
        if quem:
            client.login(username=quem, password=SENHA)
        for url in paginas:
            corpo = client.get(url).content.decode()
            if quem:  # a Bia vê o livro, mas não o prazo
                assert "Livro público com prazo" in corpo
            assert data not in corpo and "terminar até" not in corpo.lower()


def test_datas_automaticas_como_texto(client, ana):
    """Início e conclusão entram sozinhos e aparecem como texto; o prazo é o único campo à vista."""
    a, _, feito, falta = ana
    client.force_login(a)
    url = reverse("editar_registro", args=[falta.id])
    html = client.get(url).content.decode()
    assert html.index('name="terminar_ate"') < html.index('name="iniciado_em"')
    assert "pôr a data à mão" in html and 'name="concluido_em"' not in html
    # começar e concluir pelo salvamento automático preenche as duas datas, sem tocar nelas
    client.post(url, _detalhes(falta, status=Status.ESTUDANDO), HTTP_X_SALVAMENTO="automatico")
    falta.refresh_from_db()
    assert falta.iniciado_em == _hoje()
    assert f"Começou em {_hoje():%d/%m/%Y}." in client.get(url).content.decode()
    r = client.post(url, _detalhes(falta, status=Status.CONCLUIDO,
                                   iniciado_em=falta.iniciado_em.isoformat()),
                    HTTP_X_SALVAMENTO="automatico")
    assert r.json() == {"ok": True}
    falta.refresh_from_db()
    assert falta.concluido_em == _hoje()
    html = client.get(url).content.decode()
    assert f"· concluído em {_hoje():%d/%m/%Y}." in html and ">corrigir as datas<" in html
    assert 'name="concluido_em"' in html
