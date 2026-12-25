"""Uso sem rede (ADR 0133): fila das respostas e do tempo, cópia das páginas de leitura."""

from datetime import timedelta

import pytest
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from tracker import cartoes, offline, revisao, servicos
from tracker.models import Cartao, EnvioRevisao, Sessao


def _ms(dt):
    return str(int(dt.timestamp() * 1000))


def _cartao(u, frente="break the ice"):
    return cartoes.guardar(u, frente, "quebrar o gelo").cartao


# --- Marca da conta e páginas que podem ser guardadas ---------------------------------------

def test_paginas_levam_a_marca_da_conta(client, logado, criar_usuario):
    ana = logado("ana")
    r = client.get(reverse("meus_itens"))
    marca = r[offline.CABECALHO_CONTA]
    assert marca == offline.marca_conta(ana) and len(marca) == 16
    assert str(ana.pk) != marca and ana.username not in marca
    assert offline.marca_conta(criar_usuario("bia")) != marca
    # a mesma marca vai na página, para a fila
    assert f'<meta name="cotidia-conta" content="{marca}">' in r.content.decode()
    # fora do HTML (um download), sem marca: o service worker não confunde com "saiu"
    assert offline.CABECALHO_CONTA not in client.get(reverse("cartoes_anki"))


def test_quem_nao_entrou_leva_marca_vazia(client, db):
    r = client.get(reverse("entrar"))
    assert r[offline.CABECALHO_CONTA] == ""
    html = r.content.decode()
    assert "cotidia-conta" not in html and "fila.js" not in html


@pytest.mark.parametrize("nome", ["inicio", "meus_itens", "caderno", "cartoes",
                                  "revisar_cartoes", "progresso", "colecoes"])
def test_paginas_de_leitura_podem_ser_guardadas(client, logado, nome):
    logado("ana")
    assert client.get(reverse(nome))[offline.CABECALHO_GUARDAR] == "1"


def test_pagina_do_item_pode_ser_guardada(client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, "", titulo="Livro", tipo="livro")
    assert client.get(reverse("editar_registro", args=[r.id]))[offline.CABECALHO_GUARDAR] == "1"


@pytest.mark.parametrize("nome", ["conta", "novo_cartao", "levar_dados"])
def test_paginas_de_conta_e_formularios_nao_sao_guardadas(client, logado, nome):
    logado("ana")
    r = client.get(reverse(nome))
    assert r.status_code == 200 and offline.CABECALHO_GUARDAR not in r


def test_inicio_de_quem_nao_entrou_nao_e_guardado(client, db):
    r = client.get(reverse("inicio"))
    assert offline.CABECALHO_GUARDAR not in r


def test_base_carrega_a_fila_e_marca_o_sair(client, logado):
    logado("ana")
    html = client.get(reverse("meus_itens")).content.decode()
    assert 'name="csrf-token"' in html and "tracker/fila.js" in html
    assert 'data-sair' in html


def test_revisar_funciona_sem_rede(client, logado):
    u = logado("ana")
    _cartao(u)
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert "data-funciona-sem-rede" in html and 'id="fila-revisao"' in html
    assert "Fila.enviar" in html and "acertadosDesde" in html


# --- Service worker -------------------------------------------------------------------------

def test_service_worker_guarda_so_paginas_marcadas(client, db):
    js = client.get(reverse("service_worker")).content.decode()
    assert "const GUARDAR = true;" in js
    assert "X-Cotidia-Guardar" in js and "X-Cotidia-Conta" in js
    assert "apagar-copias" in js and "MAX_PAGINAS = 30" in js
    # validade: o menor entre 7 dias e o prazo do login (padrão 336 h = 14 dias)
    assert f"VALIDADE_MS = {7 * 24 * 3600 * 1000}" in js


@override_settings(SESSION_COOKIE_AGE=12 * 3600)
def test_copia_nao_vive_mais_que_o_login(client, db):
    js = client.get(reverse("service_worker")).content.decode()
    assert f"VALIDADE_MS = {12 * 3600 * 1000}" in js


@override_settings(OFFLINE_PAGINAS=False)
def test_servidor_da_turma_desliga_as_copias(client, logado):
    js = client.get(reverse("service_worker")).content.decode()
    assert "const GUARDAR = false;" in js
    # apagar o que existia: só o cache da página "sem conexão" fica
    assert "const ficam = GUARDAR ? [CACHE, PAGINAS, ESTATICOS] : [CACHE];" in js


# --- Respostas pela fila --------------------------------------------------------------------

def test_resposta_sem_login_e_401_em_json(client, db):
    r = client.post(reverse("responder_cartao"), {"id": "1", "sabia": "1"})
    assert r.status_code == 401 and r.json() == {"erro": "login"}


def test_resposta_guardada_agenda_a_partir_do_dia_em_que_foi_dada(client, logado):
    u = logado("ana")
    c = _cartao(u)
    ontem = timezone.now() - timedelta(days=1)
    r = client.post(reverse("responder_cartao"),
                    {"id": c.id, "sabia": "1", "quando_ms": _ms(ontem)})
    assert r.status_code == 200 and r.json()["ignorada"] is False
    c.refresh_from_db()
    assert c.caixa == 1
    assert c.proxima_revisao == timezone.localdate(ontem) + timedelta(days=1)
    assert abs((c.revisado_em - ontem).total_seconds()) < 1


def test_resposta_repetida_nao_sobe_duas_caixas(client, logado):
    u = logado("ana")
    c = _cartao(u)
    dados = {"id": c.id, "sabia": "1", "quando_ms": _ms(timezone.now() - timedelta(minutes=5))}
    client.post(reverse("responder_cartao"), dados)
    r = client.post(reverse("responder_cartao"), dados)
    assert r.json()["ignorada"] is True
    c.refresh_from_db()
    assert c.caixa == 1


def test_vale_a_ultima_resposta_dada_nao_a_ultima_que_chegou(client, logado):
    """Dois aparelhos: o celular respondeu sem rede às 10h ("não sabia"); o computador
    respondeu às 11h ("sabia"). O celular só manda ao meio-dia: fica a do computador."""
    u = logado("ana")
    c = _cartao(u)
    agora = timezone.now()
    client.post(reverse("responder_cartao"),
                {"id": c.id, "sabia": "1", "quando_ms": _ms(agora - timedelta(hours=1))})
    r = client.post(reverse("responder_cartao"),
                    {"id": c.id, "sabia": "0", "quando_ms": _ms(agora - timedelta(hours=2))})
    assert r.json()["ignorada"] is True
    c.refresh_from_db()
    assert c.caixa == 1


def test_resposta_velha_demais_e_ignorada(client, logado):
    u = logado("ana")
    c = _cartao(u)
    velha = timezone.now() - timedelta(days=offline.DIAS_NA_FILA + 1)
    r = client.post(reverse("responder_cartao"),
                    {"id": c.id, "sabia": "1", "quando_ms": _ms(velha)})
    assert r.status_code == 200 and r.json() == {"ignorada": True, "motivo": "velha"}
    c.refresh_from_db()
    assert c.caixa == 0 and c.revisado_em is None


def test_relogio_adiantado_vira_agora(client, logado):
    u = logado("ana")
    c = _cartao(u)
    futuro = timezone.now() + timedelta(days=3)
    client.post(reverse("responder_cartao"), {"id": c.id, "sabia": "1", "quando_ms": _ms(futuro)})
    c.refresh_from_db()
    assert c.revisado_em <= timezone.now()
    assert c.proxima_revisao == timezone.localdate() + timedelta(days=1)


def test_resposta_sem_hora_continua_como_antes(client, logado):
    u = logado("ana")
    c = _cartao(u)
    r = client.post(reverse("responder_cartao"), {"id": c.id, "sabia": "0"})
    assert r.json()["caixa"] == 0
    c.refresh_from_db()
    assert c.proxima_revisao == timezone.localdate() and c.revisado_em is not None


def test_cartao_apagado_tira_da_fila_com_404(client, logado):
    logado("ana")
    r = client.post(reverse("responder_cartao"), {"id": "999", "sabia": "1"})
    assert r.status_code == 404


def test_cartao_de_outra_pessoa_e_404_na_fila(client, logado, criar_usuario):
    c = _cartao(criar_usuario("bia"))
    logado("ana")
    r = client.post(reverse("responder_cartao"), {"id": c.id, "sabia": "1"})
    assert r.status_code == 404
    assert Cartao.objects.get(pk=c.pk).caixa == 0


# --- Tempo pela fila ------------------------------------------------------------------------

def test_tempo_guardado_vai_para_o_dia_da_rodada(client, logado):
    u = logado("ana")
    ontem = timezone.now() - timedelta(days=1)
    r = client.post(reverse("tempo_revisao"),
                    {"segundos": "300", "quando_ms": _ms(ontem), "envio": "a1"})
    assert r.json()["gravou"] is True
    s = Sessao.objects.get(usuario=u)
    assert s.data == timezone.localdate(ontem) and s.minutos == 5
    # na tela, o total é o de hoje (que ainda não tem nada)
    assert r.json()["minutos_hoje"] == 0


def test_mesmo_envio_de_tempo_conta_uma_vez(client, logado):
    u = logado("ana")
    dados = {"segundos": "300", "envio": "mesmo-envio"}
    assert client.post(reverse("tempo_revisao"), dados).json()["gravou"] is True
    r = client.post(reverse("tempo_revisao"), dados)
    assert r.json()["gravou"] is False and r.json()["motivo"] == "repetido"
    assert revisao.minutos_hoje(u) == 5
    assert EnvioRevisao.objects.filter(usuario=u).count() == 1


def test_envio_de_outra_pessoa_nao_bloqueia(client, logado, criar_usuario):
    bia = criar_usuario("bia")
    EnvioRevisao.objects.create(usuario=bia, chave="x")
    u = logado("ana")
    assert client.post(reverse("tempo_revisao"),
                       {"segundos": "120", "envio": "x"}).json()["gravou"] is True
    assert revisao.minutos_hoje(u) == 2


def test_envios_velhos_sao_apagados(client, logado):
    u = logado("ana")
    velho = EnvioRevisao.objects.create(usuario=u, chave="velho")
    EnvioRevisao.objects.filter(pk=velho.pk).update(criado_em=timezone.now() - timedelta(days=31))
    client.post(reverse("tempo_revisao"), {"segundos": "120", "envio": "novo"})
    assert list(EnvioRevisao.objects.values_list("chave", flat=True)) == ["novo"]


def test_tempo_atrasado_nao_confere_o_cronometro_de_agora(client, logado):
    """A rodada foi sem rede às 7h; às 9h, com o cronômetro de outro item ligado, a fila
    manda o tempo: ele conta (o cronômetro de agora não estava ligado às 7h)."""
    from tracker import estudo

    u = logado("ana")
    r, _ = servicos.adicionar(u, "", titulo="Livro", tipo="livro")
    estudo.iniciar_cronometro(u, r.id)
    duas_horas = timezone.now() - timedelta(hours=2)
    resp = client.post(reverse("tempo_revisao"),
                       {"segundos": "300", "quando_ms": _ms(duas_horas), "envio": "b"})
    assert resp.json()["gravou"] is True
    # e sem atraso, com o cronômetro ligado, continua sem gravar (ADR 0131)
    resp = client.post(reverse("tempo_revisao"), {"segundos": "300", "envio": "c"})
    assert resp.json()["gravou"] is False and resp.json()["motivo"] == "cronometro"


def test_tempo_velho_demais_nao_conta(client, logado):
    u = logado("ana")
    velho = timezone.now() - timedelta(days=offline.DIAS_NA_FILA + 1)
    r = client.post(reverse("tempo_revisao"),
                    {"segundos": "300", "quando_ms": _ms(velho), "envio": "v"})
    assert r.json()["gravou"] is False and r.json()["motivo"] == "velho"
    assert not Sessao.objects.filter(usuario=u).exists()
