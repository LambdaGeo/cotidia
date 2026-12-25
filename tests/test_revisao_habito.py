"""Revisão de cartões como hábito, com tempo contado (ADR 0131)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from tracker import cartoes, diario, estudo, revisao, servicos
from tracker.forms import CartaoForm
from tracker.models import Sessao, Status, TipoItem, Visibilidade


def _cartoes(u):
    r, _ = servicos.adicionar(u, "", titulo="Conversação com IA", tipo="outro")
    a = cartoes.guardar(u, "break the ice", "quebrar o gelo", registro_id=r.id,
                        topicos=["inglês"]).cartao
    b = cartoes.guardar(u, "map algebra", "álgebra de mapas", topicos=["gis"]).cartao
    c = cartoes.guardar(u, "fold", "dobra").cartao  # sem item e sem tópico
    return r, a, b, c


def test_primeira_rodada_cria_a_pratica_privada(criar_usuario):
    u = criar_usuario("ana")
    assert revisao.registro_da_revisao(u) is None
    res = revisao.registrar_tempo(u, 185)
    r = res.registro
    assert res.gravou and res.minutos_hoje == 3
    assert r.item.titulo == "Revisão de cartões" and r.item.tipo == TipoItem.PRATICA
    assert r.visibilidade == Visibilidade.PRIVADO and r.status == Status.ESTUDANDO
    assert revisao.registro_da_revisao(u) == r
    # cada pessoa tem a sua
    bia = criar_usuario("bia")
    assert revisao.registrar_tempo(bia, 60).registro != r


def test_rodadas_do_dia_somam_numa_sessao(criar_usuario):
    u = criar_usuario("ana")
    revisao.registrar_tempo(u, 120)
    revisao.registrar_tempo(u, 50)   # arredonda para 1 min
    revisao.registrar_tempo(u, 95)   # 2 min
    s = Sessao.objects.get(usuario=u)
    assert s.minutos == 5 and s.inicio is not None
    assert revisao.minutos_hoje(u) == 5


def test_pouco_tempo_nao_grava_e_limite_por_envio(criar_usuario):
    u = criar_usuario("ana")
    res = revisao.registrar_tempo(u, 20)
    assert not res.gravou and res.motivo == "pouco"
    assert not Sessao.objects.exists() and revisao.registro_da_revisao(u) is None
    revisao.registrar_tempo(u, 10 * 3600)  # nunca mais de 2 h num envio
    assert Sessao.objects.get(usuario=u).minutos == 120
    assert not revisao.registrar_tempo(u, -50).gravou


def test_cronometro_rodando_ja_conta_o_tempo(criar_usuario):
    u = criar_usuario("ana")
    r, *_ = _cartoes(u)
    estudo.iniciar_cronometro(u, r.id)
    res = revisao.registrar_tempo(u, 300)
    assert not res.gravou and res.motivo == "cronometro"
    assert not Sessao.objects.exists()
    estudo.pausar_cronometro(u)  # pausado não conta: a revisão grava
    assert revisao.registrar_tempo(u, 300).gravou


def test_nota_conta_cartoes_por_topico_com_ou_sem_item(criar_usuario):
    u = criar_usuario("ana")
    _, a, b, c = _cartoes(u)
    for x in (a, b, c):
        cartoes.responder(u, x.id, sabia=True)
    revisao.registrar_tempo(u, 240)
    s = Sessao.objects.get(usuario=u)
    assert s.nota == "Cartões revisados hoje: 3 (gis 1, inglês 1, sem tópico 1)."
    # nota escrita pela pessoa fica
    s.nota = "revisei no ônibus"
    s.save()
    revisao.registrar_tempo(u, 60)
    assert Sessao.objects.get(usuario=u).nota == "revisei no ônibus"


def test_vira_habito_com_meta_e_aparece_no_dia(criar_usuario):
    u = criar_usuario("ana")
    r = revisao.registrar_tempo(u, 120).registro
    servicos.atualizar_registro(u, r.id, meta_semanal=5)
    dia = [d for d in estudo.do_dia(u) if d.registro.id == r.id][0]
    assert dia.revisao and dia.feito and dia.minutos_hoje == 2
    assert estudo.semanas([r])[r.id].feitos == 1
    assert estudo.ofensiva(u).semana_atual.minutos == 2


def test_fora_de_continuar_e_das_fontes_de_cartao(criar_usuario):
    u = criar_usuario("ana")
    fonte, *_ = _cartoes(u)
    estudo.registrar_sessao(u, fonte.id, 10)
    r = revisao.registrar_tempo(u, 120).registro
    assert [p.registro.id for p in estudo.para_continuar(u)] == [fonte.id]
    ids = [v for v, _ in CartaoForm(usuario=u).fields["registro"].choices]
    assert fonte.id in ids and r.id not in ids


def test_apagar_o_item_desfaz_a_ligacao_e_recria(criar_usuario):
    u = criar_usuario("ana")
    r = revisao.registrar_tempo(u, 120).registro
    r.delete()
    assert revisao.registro_da_revisao(u) is None
    novo = revisao.registrar_tempo(u, 120).registro
    assert novo.id != r.id


def test_sessao_de_ontem_nao_recebe_o_tempo_de_hoje(criar_usuario):
    u = criar_usuario("ana")
    agora = timezone.now()
    revisao.registrar_tempo(u, 120, agora=agora - timedelta(days=1))
    revisao.registrar_tempo(u, 120, agora=agora)
    assert sorted(Sessao.objects.values_list("minutos", flat=True)) == [2, 2]


def test_endpoint_e_tela(client, logado):
    u = logado("ana")
    _cartoes(u)
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert reverse("tempo_revisao") in html
    assert 'id="explicacao-tempo"' in html and "conta sozinho" in html
    resp = client.post(reverse("tempo_revisao"), {"segundos": "130"}).json()
    r = revisao.registro_da_revisao(u)
    assert resp == {"gravou": True, "motivo": "", "minutos_hoje": 2, "habito": False,
                    "url": reverse("editar_registro", args=[r.id]), "registro_id": r.id}
    assert client.post(reverse("tempo_revisao"), {"segundos": "abc"}).json()["gravou"] is False
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert "Revisão de cartões: 2 min hoje." in html and 'data-base="2"' in html
    assert client.get(reverse("tempo_revisao")).status_code == 405


def test_endpoint_pede_login(client, db):
    # Sem login, 401 em JSON (ADR 0133): a fila do aparelho guarda o tempo até entrar de novo.
    resp = client.post(reverse("tempo_revisao"), {"segundos": "120"})
    assert resp.status_code == 401 and resp.json() == {"erro": "login"}
    assert not Sessao.objects.exists()


def test_inicio_leva_o_habito_de_revisao_para_o_revisar(client, logado):
    u = logado("ana")
    r = revisao.registrar_tempo(u, 120).registro
    servicos.atualizar_registro(u, r.id, meta_semanal=7)
    Sessao.objects.all().delete()  # ainda não feito hoje
    html = client.get(reverse("inicio")).content.decode()
    assert 'aria-label="Revisar os cartões agora"' in html


def test_nota_automatica_fica_fora_do_caderno(criar_usuario):
    u = criar_usuario("ana")
    _, a, *_ = _cartoes(u)
    cartoes.responder(u, a.id, sabia=True)
    revisao.registrar_tempo(u, 120)
    hoje = timezone.localdate()
    assert diario.ultima_anotacao(u, hoje) is None and diario.do_usuario(u) == []
    assert revisao.PREFIXO_NOTA == diario._NOTA_AUTOMATICA


def test_relogio_ao_lado_do_contador(client, logado):
    u = logado("ana")
    r, *_ = _cartoes(u)
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert 'id="relogio" role="timer"' in html
    estudo.iniciar_cronometro(u, r.id)  # o cronômetro já conta: sem relógio na revisão
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert 'id="relogio"' not in html and "está contando este tempo" in html
    assert "Pausar e contar aqui" in html and reverse("pausar_cronometro") in html


def test_fim_da_rodada_pergunta_o_dia_sem_gravar(client, logado):
    """Tempo já mandado no meio da rodada: o fim manda 0 s e recebe a linha do dia."""
    u = logado("ana")
    client.post(reverse("tempo_revisao"), {"segundos": "130"})
    resp = client.post(reverse("tempo_revisao"), {"segundos": "0"}).json()
    assert resp["gravou"] is False and resp["minutos_hoje"] == 2 and resp["url"]
    assert Sessao.objects.get(usuario=u).minutos == 2


def test_meta_escolhida_no_fim_da_rodada(client, logado):
    """O topo não repete o convite; as fichas do fim salvam a meta sem sair da revisão."""
    u = logado("ana")
    _cartoes(u)
    r = revisao.registrar_tempo(u, 130).registro
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert "#meta-habito" not in html and 'id="escolher-meta"' in html
    resp = client.post(reverse("meta_do_habito", args=[r.id]), {"meta_semanal": "7"},
                       HTTP_X_SALVAMENTO="automatico")
    assert resp.json() == {"ok": True, "meta": 7}
    r.refresh_from_db()
    assert r.meta_semanal == 7
    # sem mensagem guardada para a próxima página
    assert "Meta:" not in client.get(reverse("cartoes")).content.decode()
    resp = client.post(reverse("meta_do_habito", args=[r.id]), {"meta_semanal": "7"})
    assert "Meta: todo dia." in client.get(resp["Location"]).content.decode()


def test_comecar_a_revisao_leva_ao_revisar_sem_cronometro(client, logado):
    from tracker.models import Cronometro

    u = logado("ana")
    r = revisao.registrar_tempo(u, 130).registro
    resp = client.post(reverse("iniciar_cronometro", args=[r.id]))
    assert resp.status_code == 302 and resp["Location"] == reverse("revisar_cartoes")
    assert not Cronometro.objects.filter(usuario=u).exists()
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Revisar adiantado" in html and "Prática do Cotidia" in html
    assert reverse("iniciar_cronometro", args=[r.id]) not in html
    # outro item continua com o cronômetro comum
    outro, *_ = _cartoes(u)
    client.post(reverse("iniciar_cronometro", args=[outro.id]))
    assert Cronometro.objects.get(usuario=u).registro_id == outro.id


def test_cronometro_antigo_na_revisao_nao_soma_com_a_rodada(criar_usuario):
    """Um cronômetro aberto antes nesse item: a rodada não grava; só o cronômetro conta."""
    from tracker.models import Cronometro

    u = criar_usuario("ana")
    r = revisao.registrar_tempo(u, 130).registro
    Cronometro.objects.create(usuario=u, registro=r, inicio=timezone.now() - timedelta(minutes=3))
    assert revisao.registrar_tempo(u, 180).motivo == "cronometro"
    estudo.parar_cronometro(u)
    assert revisao.minutos_hoje(u) == 2 + 3


def test_pagina_da_revisao_so_com_o_que_faz_sentido(client, logado):
    u = logado("ana")
    _cartoes(u)
    r = revisao.registrar_tempo(u, 130).registro
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "2 min" in html and 'id="meta-habito"' in html
    assert reverse("revisar_cartoes") in html and "3 para hoje" in html
    for fora in ("Etapas:", 'data-aba="cartoes"', "Avaliação", "Estou produzindo",
                 reverse("lancar_sessao_geral"), "Foco 25",
                 reverse("remover_registro", args=[r.id])):
        assert fora not in html, fora


def test_revisao_nao_se_lanca_a_mao(client, logado):
    u = logado("ana")
    r = revisao.registrar_tempo(u, 130).registro
    client.post(reverse("feito_hoje", args=[r.id]), {"minutos": "15"})
    with pytest.raises(servicos.Invalido):
        estudo.registrar_sessao(u, r.id, 10)
    assert revisao.minutos_hoje(u) == 2
    html = client.get(reverse("lancar_sessao_geral")).content.decode()
    assert f'value="{r.id}"' not in html


def test_habito_de_hoje_sem_ja_fiz_para_a_revisao(client, logado):
    u = logado("ana")
    r = revisao.registrar_tempo(u, 130).registro
    servicos.atualizar_registro(u, r.id, meta_semanal=7)
    Sessao.objects.all().delete()
    html = client.get(reverse("inicio")).content.decode()
    assert reverse("feito_hoje", args=[r.id]) not in html


def test_dia_sem_cartoes_vencidos_leva_a_revisao_adiantada(client, logado):
    from tracker.models import Cartao

    u = logado("ana")
    _cartoes(u)
    r = revisao.registrar_tempo(u, 130).registro
    servicos.atualizar_registro(u, r.id, meta_semanal=7)
    Sessao.objects.all().delete()
    Cartao.objects.update(proxima_revisao=timezone.localdate() + timedelta(days=3))
    html = client.get(reverse("inicio")).content.decode()
    assert reverse("revisar_cartoes") + "?todos=1" in html and "dá para adiantar" in html
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert "Revisar adiantado" in html and "também conta no hábito" in html


def test_inicio_sem_entrada_duplicada_com_o_habito(client, logado):
    u = logado("ana")
    _cartoes(u)
    html = client.get(reverse("inicio")).content.decode()
    assert "para revisar hoje" in html  # sem hábito: a linha do Caderno fica
    r = revisao.registrar_tempo(u, 130).registro
    servicos.atualizar_registro(u, r.id, meta_semanal=7)
    Sessao.objects.all().delete()
    html = client.get(reverse("inicio")).content.decode()
    assert "para revisar hoje" not in html and "3 para hoje" in html
    revisao.registrar_tempo(u, 130)  # feito: a linha do Caderno volta com o que sobrou
    html = client.get(reverse("inicio")).content.decode()
    assert "cartões para revisar hoje" in html and "3 para hoje" not in html


def test_biblioteca_mostra_pratica_do_cotidia(client, logado):
    u = logado("ana")
    _cartoes(u)
    revisao.registrar_tempo(u, 130)
    html = client.get(reverse("meus_itens") + "?f=1&visao=lista").content.decode()
    assert "Prática do Cotidia" in html


def test_parar_aqui_no_meio_da_rodada(client, logado):
    """Desistir no meio: há "Parar aqui", que volta aos cartões ou resume o que foi feito."""
    u = logado("ana")
    _cartoes(u)
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert 'id="parar-aqui"' in html and f'data-voltar="{reverse("cartoes")}"' in html
    assert "Continuar de onde parei" in html and "Você parou aqui" in html
