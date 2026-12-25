"""Progresso dentro do item, datas, meta anual e calendário (ADR 0024)."""

from datetime import date, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from tracker import estudo, portabilidade, servicos
from tracker.models import Registro, Sessao

HOJE = timezone.localdate()


def _livro(u, titulo="Map Algebra", **kw):
    r, _ = servicos.adicionar(u, "", titulo=titulo, tipo="livro", **kw)
    return r


def test_unidade_conforme_o_tipo(criar_usuario):
    u = criar_usuario("ana")
    assert _livro(u).unidade == "páginas"
    r, _ = servicos.adicionar(u, "", titulo="Curso", tipo="curso")
    assert r.unidade == "aulas"
    r, _ = servicos.adicionar(u, "", titulo="Repo", tipo="repositorio")
    assert r.unidade == "partes"


def test_datas_automaticas_pelo_status(criar_usuario):
    u = criar_usuario("ana")
    r = _livro(u)
    assert r.iniciado_em is None and r.concluido_em is None
    r = servicos.atualizar_registro(u, r.id, status="estudando", total=300, posicao=120)
    assert r.iniciado_em == HOJE and r.percentual == 40
    r = servicos.atualizar_registro(u, r.id, status="concluido")
    assert r.concluido_em == HOJE and r.posicao == 300  # concluir leva ao fim
    r = servicos.atualizar_registro(u, r.id, status="estudando")
    assert r.concluido_em is None  # reabrir apaga a conclusão
    criado_concluido, _ = servicos.adicionar(u, "", titulo="Lido", status="concluido")
    assert criado_concluido.iniciado_em == criado_concluido.concluido_em == HOJE


@pytest.mark.parametrize("campos,erro", [
    ({"total": 100, "posicao": 150}, "passa do total"),
    ({"total": 0}, "pelo menos 1"),
    ({"iniciado_em": HOJE + timedelta(days=1)}, "futuro"),
    ({"status": "concluido", "iniciado_em": HOJE, "concluido_em": HOJE - timedelta(days=3)},
     "antes do início"),
])
def test_validacoes(criar_usuario, campos, erro):
    u = criar_usuario("ana")
    r = _livro(u)
    with pytest.raises(servicos.Invalido, match=erro):
        servicos.atualizar_registro(u, r.id, **campos)


def test_sessao_com_onde_parei_avanca_o_item(criar_usuario):
    u = criar_usuario("ana")
    r = _livro(u)
    servicos.atualizar_registro(u, r.id, total=300)
    ontem = HOJE - timedelta(days=1)
    estudo.registrar_sessao(u, r.id, 45, ontem, "cap. 1", posicao=30)
    r.refresh_from_db()
    assert (r.status, r.posicao, r.iniciado_em) == ("estudando", 30, ontem)
    assert Sessao.objects.get().posicao == 30
    with pytest.raises(servicos.Invalido, match="entre 0 e 300"):
        estudo.registrar_sessao(u, r.id, 10, posicao=400)


def test_cronometro_grava_onde_parei(criar_usuario):
    u = criar_usuario("ana")
    r = _livro(u)
    inicio = timezone.now() - timedelta(minutes=50)
    estudo.iniciar_cronometro(u, r.id, agora=inicio)
    s = estudo.parar_cronometro(u, "li", posicao=80)
    r.refresh_from_db()
    assert s.minutos == 50 and r.posicao == 80 and r.status == "estudando"


def test_previsao_de_termino(criar_usuario):
    u = criar_usuario("ana")
    r = _livro(u)
    servicos.atualizar_registro(u, r.id, status="estudando", total=300, posicao=100)
    r.refresh_from_db()
    # progresso digitado de uma vez não vira ritmo
    p = estudo.previsao(r, hoje=HOJE)
    assert (p.restante, p.minutos, p.dias) == (200, None, None)
    # 3 sessões com "parei em" ao longo de 10 dias: de 0 a 100, com 200 min depois da 1ª
    estudo.registrar_sessao(u, r.id, 30, HOJE - timedelta(days=10), posicao=0)
    estudo.registrar_sessao(u, r.id, 100, HOJE - timedelta(days=5), posicao=50)
    estudo.registrar_sessao(u, r.id, 100, HOJE - timedelta(days=1), posicao=100)
    r.refresh_from_db()
    p = estudo.previsao(r, hoje=HOJE)
    assert (p.restante, p.minutos, p.dias) == (200, 400, 20)  # 2 min/página; 10 páginas/dia
    assert p.termino == HOJE + timedelta(days=20)
    # pouco tempo de dados: sem estimativa
    assert estudo.previsao(r, hoje=HOJE - timedelta(days=5)).dias is None
    r.total = None
    assert estudo.previsao(r, HOJE) is None


def test_pagina_do_registro_mostra_progresso_e_previsao(client, logado):
    u = logado("ana")
    r = _livro(u)
    url = reverse("editar_registro", args=[r.id])
    resposta = client.post(url, {"status": "estudando", "visibilidade": "privado", "notas": "",
                                 "iniciado_em": (HOJE - timedelta(days=6)).isoformat()})
    assert resposta.status_code == 302
    assert "Progresso: <strong>sem medida</strong>" in client.get(url).content.decode()
    # progresso agora tem formulário próprio, na aba Estudo
    client.post(reverse("progresso_do_item", args=[r.id]),
                {"medida": "", "posicao": "120", "total": "300"})
    estudo.registrar_sessao(u, r.id, 240, HOJE - timedelta(days=1))
    html = client.get(url).content.decode()
    assert "40%</span><span class=\"ip-texto\">120 de 300 páginas</span>" in html
    assert "Faltam 180 páginas.</p>" in html  # sem sessões com "parei em": não estima
    erro = client.post(reverse("progresso_do_item", args=[r.id]),
                       {"medida": "", "posicao": "500", "total": "300"}, follow=True)
    assert "passa do total" in erro.content.decode()
    # salvar as anotações não mexe no progresso
    client.post(url, {"status": "estudando", "visibilidade": "privado", "notas": "oi"})
    r.refresh_from_db()
    assert (r.posicao, r.total) == (120, 300)
    # e-book: porcentagem, total 100
    client.post(reverse("progresso_do_item", args=[r.id]),
                {"medida": "percentual", "posicao": "37", "total": ""})
    r.refresh_from_db()
    assert (r.medida, r.posicao, r.total) == ("percentual", 37, 100)
    assert "Progresso: <strong>37%</strong>" in client.get(url).content.decode()
    assert "37%" in client.get(reverse("meus_itens")).content.decode()


def test_calendario(criar_usuario):
    u = criar_usuario("ana")
    r = _livro(u)
    hoje = date(2026, 11, 29)
    for dias_atras, minutos in ((0, 20), (1, 50), (2, 90), (3, 200), (40, 15)):
        Sessao.objects.create(usuario=u, registro=r, data=hoje - timedelta(days=dias_atras),
                              minutos=minutos)
    c = estudo.calendario(u, hoje)
    niveis = {d.data: d.nivel for _, _, d in c.celulas if d.minutos}
    assert niveis == {hoje: 1, hoje - timedelta(days=1): 2, hoje - timedelta(days=2): 3,
                      hoje - timedelta(days=3): 4, hoje - timedelta(days=40): 1}
    assert c.dias_com_estudo == 5 and c.total_minutos == 375
    assert len(c.semanas) in (53, 54) and [n for _, n in c.meses][-1] == "nov"
    assert sum(1 for _ in c.celulas) == 365


def test_ano_em_numeros_e_meta_anual(criar_usuario):
    u = criar_usuario("ana")
    ano = HOJE.year
    for titulo, tipo in (("A", "livro"), ("B", "livro"), ("C", "curso")):
        r, _ = servicos.adicionar(u, "", titulo=titulo, tipo=tipo, topicos=["gis"])
        servicos.atualizar_registro(u, r.id, status="concluido")
    estudo.registrar_sessao(u, r.id, 60, HOJE)
    if HOJE.day > 1 or HOJE.month > 1:
        estudo.registrar_sessao(u, r.id, 30, HOJE - timedelta(days=1))
    estudo.definir_meta_anual(u, ano, 12, "livro")
    estudo.definir_meta_anual(u, ano, 20)
    estudo.definir_meta_anual(u, ano, 10, "livro")  # atualiza, não duplica
    metas = {m.meta.tipo: (m.feitos, m.meta.quantidade, m.rotulo)
             for m in estudo.metas_do_ano(u, ano)}
    assert metas == {"livro": (2, 10, "livros"), "": (3, 20, "itens")}
    n = estudo.ano_em_numeros(u, ano)
    assert len(n.concluidos) == 3 and dict(n.por_tipo) == {"Livro": 2, "Curso": 1}
    assert n.topicos[0][0] == "gis" and n.maior_sequencia >= 1 and ano in n.anos


def test_paginas_de_meta_anual(client, logado, criar_usuario):
    u = logado("ana")
    client.post(reverse("meta_anual"), {"ano": HOJE.year, "quantidade": 12, "tipo": "livro"})
    r = client.post(reverse("meta_anual"), {"ano": HOJE.year, "quantidade": 12, "tipo": "livro"})
    assert "aba=ano" in r.url
    html = client.get(r.url).content.decode()
    assert "Meta: 12 livros" in html and "em números" in html and "<svg" in html
    assert "Meta: 12 livros" not in client.get(reverse("progresso")).content.decode()
    meta = u.metas_anuais.get()
    outra = criar_usuario("bia")
    client.force_login(outra)
    assert client.post(reverse("remover_meta_anual", args=[meta.id])).status_code == 404
    client.force_login(u)
    client.post(reverse("remover_meta_anual", args=[meta.id]))
    assert not u.metas_anuais.exists()


def test_json_leva_progresso_e_datas(criar_usuario):
    u = criar_usuario("ana")
    r = _livro(u)
    servicos.atualizar_registro(u, r.id, status="estudando", total=300, posicao=120)
    estudo.registrar_sessao(u, r.id, 30, posicao=120)
    dados = portabilidade.exportar(u)
    bia = criar_usuario("bia")
    portabilidade.importar(bia, dados)
    copia = Registro.objects.get(usuario=bia)
    assert (copia.posicao, copia.total, copia.iniciado_em) == (120, 300, HOJE)
    assert Sessao.objects.get(usuario=bia).posicao == 120



def test_pratica_pode_ter_etapas(client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, "https://duolingo.com", titulo="Duolingo", tipo="pratica")
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Etapas: <strong>nenhuma</strong>" in html
    client.post(reverse("progresso_do_item", args=[r.id]),
                {"medida": "unidades", "posicao": "3", "total": "8"})
    r.refresh_from_db()
    assert r.progresso_texto == "3 de 8 unidades"
    assert (estudo.previsao(r).minutos, estudo.previsao(r).dias) == (None, None)
    assert "3 de 8 unidades" in client.get(reverse("editar_registro", args=[r.id])).content.decode()


def test_total_sem_posicao_e_zero_por_cento(client, logado):
    """Com total e sem posição, a barra fica vazia (antes aparecia cheia)."""
    from tracker import servicos

    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Mythical", tipo="livro")
    r.total = 322
    r.save()
    assert r.percentual == 0
    html = client.get("/meus/?visao=cards").content.decode()
    assert 'style="width:0%"' in html and "width:None%" not in html


def test_meta_de_prazo_mostra_ritmo_necessario(client, logado):
    """ADR 0107: curso em % com "terminar até" mostra quanto avançar por semana."""
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Busuu", tipo="curso", status="estudando")
    servicos.atualizar_registro(ana, r.id, medida="percentual", posicao=49)
    url = reverse("editar_registro", args=[r.id])
    html = client.get(url).content.decode()
    # as duas metas à vista, sem passar pelo menu ⋯
    assert "Meta: <strong>nenhuma</strong>" in html and "Prazo: <strong>nenhum</strong>" in html
    assert "Meta do hábito…" not in html
    prazo = HOJE + timedelta(days=51)
    client.post(reverse("meta_de_prazo", args=[r.id]), {"terminar_ate": prazo.isoformat()})
    r = servicos.meu_registro(ana, r.id)
    assert r.terminar_ate == prazo
    p = estudo.prazo(r, estudo.previsao(r))
    assert p.restante == 51 and p.por_semana == 7 and p.por_dia is None and p.folga is None
    html = client.get(url).content.decode()
    assert "uns <strong>7% por semana</strong>" in html
    assert f"terminar até {prazo:%d/%m/%Y}" in html
    # prazo no passado é recusado; vazio tira a meta
    client.post(reverse("meta_de_prazo", args=[r.id]),
                {"terminar_ate": (HOJE - timedelta(days=1)).isoformat()})
    assert servicos.meu_registro(ana, r.id).terminar_ate == prazo
    client.post(reverse("meta_de_prazo", args=[r.id]), {"terminar_ate": ""})
    assert servicos.meu_registro(ana, r.id).terminar_ate is None


def test_prazo_por_dia_vencido_e_ritmo(criar_usuario):
    u = criar_usuario("ana")
    r = _livro(u, status="estudando")
    r.total, r.posicao = 100, 40
    r.terminar_ate = HOJE + timedelta(days=6)
    p = estudo.prazo(r, estudo.previsao(r, HOJE), HOJE)
    assert p.por_dia == 10 and p.por_semana is None
    r.terminar_ate = HOJE - timedelta(days=2)
    assert estudo.prazo(r, estudo.previsao(r, HOJE), HOJE).vencido
    # com ritmo medido: termina em 60 dias; prazo em 30 → atrasado
    r.terminar_ate = HOJE + timedelta(days=30)
    p = estudo.prazo(r, estudo.Previsao(60, None, 60), HOJE)
    assert p.atrasado and p.folga == -30
    r.status = "concluido"
    assert estudo.prazo(r, None, HOJE) is None


def test_prazo_vai_e_volta_na_exportacao(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    r = _livro(ana, status="estudando")
    prazo = HOJE + timedelta(days=90)
    servicos.atualizar_registro(ana, r.id, terminar_ate=prazo)
    portabilidade.importar(bia, portabilidade.exportar(ana))
    assert Registro.objects.get(usuario=bia).terminar_ate == prazo
