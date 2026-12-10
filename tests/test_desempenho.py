"""Desempenho com muitos dados (ADR 0097): o que não pode voltar a crescer com o uso."""
import gzip
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from tracker import cartoes, colecoes, estudo, servicos


def test_topicos_em_uso_conta_itens_e_cartoes_separados(criar_usuario):
    ana = criar_usuario("ana")
    a, _ = servicos.adicionar(ana, "https://a.org", titulo="A")
    b, _ = servicos.adicionar(ana, "https://b.org", titulo="B")
    servicos.atualizar_registro(ana, a.id, topicos=["inglês", "gramática"])
    servicos.atualizar_registro(ana, b.id, topicos=["gramática"])
    # "inglês" em 1 item e 2 cartões passa "gramática" (2 itens); empate vai por nome.
    cartoes.guardar(ana, "break the ice", "quebrar o gelo", topicos=["inglês"])
    cartoes.guardar(ana, "look up", "procurar", topicos=["inglês", "verbos"])
    assert servicos.topicos_em_uso(ana) == ["inglês", "gramática", "verbos"]
    assert servicos.topicos_em_uso(ana, limite=1) == ["inglês"]


def test_colecao_calcula_os_topicos_mais_usados_uma_vez(client, logado, monkeypatch):
    ana = logado("ana")
    col = colecoes.criar_colecao(ana, "Leituras")
    for i in range(6):
        r, _ = servicos.adicionar(ana, f"https://x.org/{i}", titulo=f"Item {i}")
        servicos.atualizar_registro(ana, r.id, topicos=[f"tópico {i}"])
        colecoes.adicionar_a_colecao(ana, col.id, r.id)
    chamadas = []
    original = servicos.topicos_em_uso
    monkeypatch.setattr(servicos, "topicos_em_uso",
                        lambda u, **kw: chamadas.append(u) or original(u, **kw))
    html = client.get(reverse("colecao", args=[col.id])).content.decode()
    assert html.count('class="campo-topicos"') == 6
    assert len(chamadas) == 1


def test_caderno_abre_nos_ultimos_tres_meses(client, logado):
    ana = logado("ana")
    hoje = timezone.localdate()
    r, _ = servicos.adicionar(ana, "https://a.org", titulo="Designing Data")
    estudo.registrar_sessao(ana, r.id, 30, hoje, nota="recente")
    estudo.registrar_sessao(ana, r.id, 30, hoje - timedelta(days=200), nota="antiga")
    html = client.get(reverse("caderno")).content.decode()
    assert "recente" in html and "antiga" not in html
    assert "periodo=tudo" in html  # o resto continua a um toque
    tudo = client.get(reverse("caderno"), {"periodo": "tudo"}).content.decode()
    assert "antiga" in tudo
    # links antigos ("?periodo=") e o filtro por item mostram tudo
    assert "antiga" in client.get(reverse("caderno"), {"periodo": ""}).content.decode()
    assert "antiga" in client.get(reverse("caderno"), {"item": r.id}).content.decode()
    # o .md baixado sem período leva tudo, como antes
    assert "antiga" in client.get(reverse("caderno_md")).content.decode()


def test_caderno_sem_nada_recente_mostra_as_antigas(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://a.org", titulo="Designing Data")
    estudo.registrar_sessao(ana, r.id, 30, timezone.localdate() - timedelta(days=200),
                            nota="antiga")
    assert "antiga" in client.get(reverse("caderno")).content.decode()


def test_css_em_arquivo_e_pagina_comprimida(client, logado):
    logado("ana")
    r = client.get(reverse("progresso"), headers={"accept-encoding": "gzip"})
    assert r["Content-Encoding"] == "gzip"
    html = gzip.decompress(r.content).decode()
    assert "tracker/cotidia.css" in html and "--tinta:" not in html
