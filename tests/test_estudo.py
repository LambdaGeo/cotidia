from datetime import date, datetime, timedelta

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse
from django.utils import timezone

from tracker import estudo, servicos
from tracker.models import Sessao, TipoMeta

# 2026-11-23 é uma segunda-feira
SEG = date(2026, 11, 23)


@pytest.fixture
def ana_reg(criar_usuario):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN)
    return ana, r


def _sessao(u, r, d, m=30):
    return Sessao.objects.create(usuario=u, registro=r, data=d, minutos=m)


def test_lancar_sessao_valida(ana_reg):
    ana, r = ana_reg
    estudo.registrar_sessao(ana, r.id, 40)
    with pytest.raises(servicos.Invalido):
        estudo.registrar_sessao(ana, r.id, 0)
    with pytest.raises(servicos.Invalido):
        estudo.registrar_sessao(ana, r.id, 10, timezone.localdate() + timedelta(days=1))
    assert estudo.minutos_por_registro(ana) == {r.id: 40}


def test_nao_lanca_em_registro_alheio(ana_reg, criar_usuario):
    _, r = ana_reg
    bia = criar_usuario("bia")
    with pytest.raises(servicos.NaoEncontrado):
        estudo.registrar_sessao(bia, r.id, 10)
    with pytest.raises(servicos.NaoEncontrado):
        estudo.iniciar_cronometro(bia, r.id)


def test_cronometro(ana_reg):
    ana, r = ana_reg
    t0 = timezone.make_aware(datetime(2026, 11, 25, 9, 0))
    estudo.iniciar_cronometro(ana, r.id, agora=t0)
    s = estudo.parar_cronometro(ana, "cap. 1", agora=t0 + timedelta(minutes=47, seconds=50))
    assert (s.minutos, s.data, s.nota) == (47, date(2026, 11, 25), "cap. 1")
    assert estudo.cronometro_ativo(ana) is None
    # menos de 1 minuto: descartado
    estudo.iniciar_cronometro(ana, r.id, agora=t0)
    assert estudo.parar_cronometro(ana, agora=t0 + timedelta(seconds=30)) is None
    # esqueceu ligado: limitado a 12 h
    estudo.iniciar_cronometro(ana, r.id, agora=t0)
    assert estudo.parar_cronometro(ana, agora=t0 + timedelta(days=2)).minutos == 720


def test_iniciar_outro_encerra_o_anterior(ana_reg):
    ana, r = ana_reg
    r2, _ = servicos.adicionar(ana, "https://x.org", titulo="Outro")
    t0 = timezone.make_aware(datetime(2026, 11, 25, 9, 0))
    estudo.iniciar_cronometro(ana, r.id, agora=t0)
    estudo.iniciar_cronometro(ana, r2.id, agora=t0 + timedelta(minutes=20))
    assert Sessao.objects.get().minutos == 20
    assert estudo.cronometro_ativo(ana).registro_id == r2.id


def test_ofensiva_por_dias(ana_reg):
    ana, r = ana_reg
    estudo.definir_meta(ana, TipoMeta.DIAS, 2)
    # 3 semanas anteriores cumpridas, uma falha antes delas
    for semanas_atras in (1, 2, 3):
        s = SEG - timedelta(weeks=semanas_atras)
        _sessao(ana, r, s)
        _sessao(ana, r, s + timedelta(days=2))
    _sessao(ana, r, SEG - timedelta(weeks=4))  # só 1 dia: não cumpriu
    # semana atual ainda não cumprida: não quebra, mas não conta
    _sessao(ana, r, SEG)
    o = estudo.ofensiva(ana, hoje=SEG + timedelta(days=3))
    assert o.semanas == 3 and o.semana_atual.dias == 1
    # cumprindo a semana atual, ela entra na conta
    _sessao(ana, r, SEG + timedelta(days=1))
    assert estudo.ofensiva(ana, hoje=SEG + timedelta(days=3)).semanas == 4


def test_semana_sem_estudo_zera(ana_reg):
    ana, r = ana_reg
    estudo.definir_meta(ana, TipoMeta.DIAS, 1)
    _sessao(ana, r, SEG - timedelta(weeks=2))
    assert estudo.ofensiva(ana, hoje=SEG).semanas == 0


def test_ofensiva_por_minutos(ana_reg):
    ana, r = ana_reg
    estudo.definir_meta(ana, TipoMeta.MINUTOS, 120)
    _sessao(ana, r, SEG - timedelta(weeks=1), 90)
    _sessao(ana, r, SEG - timedelta(weeks=1) + timedelta(days=4), 40)
    o = estudo.ofensiva(ana, hoje=SEG)
    assert o.semanas == 1


def test_meta_invalida(ana_reg):
    ana, _ = ana_reg
    with pytest.raises(servicos.Invalido):
        estudo.definir_meta(ana, TipoMeta.DIAS, 8)


def test_painel_agrupa_por_topico_e_colecao(ana_reg):
    from tracker import colecoes

    ana, r = ana_reg
    servicos.definir_topicos(r, ["gis", "map algebra"])
    c = colecoes.criar_colecao(ana, "Artigo")
    colecoes.adicionar_a_colecao(ana, c.id, r.id)
    _sessao(ana, r, SEG, 50)
    p = estudo.painel(ana, hoje=SEG)
    assert p.total_minutos == 50
    assert dict(p.por_topico) == {"gis": 50, "map algebra": 50}
    assert [(n, t) for n, _, t in p.por_colecao] == [("Artigo", 50)]


def test_paginas(client, ana_reg, criar_usuario):
    ana, r = ana_reg
    client.force_login(ana)
    client.post(reverse("lancar_sessao", args=[r.id]), {"minutos": "35", "nota": "intro"})
    assert Sessao.objects.get().minutos == 35
    assert "35 min" in client.get(reverse("progresso")).content.decode()
    client.post(reverse("iniciar_cronometro", args=[r.id]))
    assert "Parar" in client.get(reverse("meus_itens")).content.decode()
    # outra pessoa não vê nem apaga as sessões
    s = Sessao.objects.get()
    client.force_login(criar_usuario("bia"))
    assert client.post(reverse("remover_sessao", args=[s.id])).status_code == 404
    assert client.post(reverse("lancar_sessao", args=[r.id]), {"minutos": "5"}).status_code == 404
    assert "intro" not in client.get(reverse("perfil", args=["ana"])).content.decode()


def test_pausar_nao_conta_o_tempo_parado(ana_reg):
    ana, r = ana_reg
    t0 = timezone.make_aware(datetime(2026, 11, 25, 9, 0))
    estudo.iniciar_cronometro(ana, r.id, agora=t0)
    estudo.pausar_cronometro(ana, agora=t0 + timedelta(minutes=20))
    c = estudo.cronometro_ativo(ana)
    assert c.pausado and c.segundos(t0 + timedelta(hours=3)) == 20 * 60
    estudo.retomar_cronometro(ana, agora=t0 + timedelta(minutes=50))
    s = estudo.parar_cronometro(ana, agora=t0 + timedelta(minutes=65))
    assert s.minutos == 35  # 20 antes da pausa + 15 depois
    # parar enquanto pausado grava só o que contou
    estudo.iniciar_cronometro(ana, r.id, agora=t0)
    estudo.pausar_cronometro(ana, agora=t0 + timedelta(minutes=10))
    assert estudo.parar_cronometro(ana, agora=t0 + timedelta(hours=5)).minutos == 10


def test_botoes_de_pausa(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://x.org", titulo="Gemini")
    client.post(reverse("iniciar_cronometro", args=[r.id]))
    assert 'aria-label="Pausar"' in client.get(reverse("progresso")).content.decode()
    client.post(reverse("pausar_cronometro"), {"acao": "pausar"})
    pagina = client.get(reverse("progresso")).content.decode()
    assert 'aria-label="Continuar"' in pagina and "(pausado)" in pagina
    client.post(reverse("pausar_cronometro"), {"acao": "retomar"})
    assert not estudo.cronometro_ativo(ana).pausado


def test_descartar_sessao_nao_grava_nada(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://x.org", titulo="Gemini")
    client.post(reverse("iniciar_cronometro", args=[r.id]))
    client.post(reverse("parar_cronometro"), {"acao": "descartar", "nota": "x"})
    assert estudo.cronometro_ativo(ana) is None
    assert not Sessao.objects.exists()


def test_continuar_lista_os_estudados_por_ultimo(client, logado):
    ana = logado("ana")
    a, _ = servicos.adicionar(ana, "https://a.org", titulo="Gemini", status="estudando")
    b, _ = servicos.adicionar(ana, "https://b.org", titulo="Busuu", status="estudando")
    c, _ = servicos.adicionar(ana, "https://c.org", titulo="Livro concluído", status="concluido")
    servicos.adicionar(ana, "https://d.org", titulo="Novo", status="estudando")
    hoje = timezone.localdate()
    estudo.registrar_sessao(ana, a.id, 30, data=hoje - timedelta(days=2))
    estudo.registrar_sessao(ana, b.id, 20, data=hoje)
    estudo.registrar_sessao(ana, c.id, 50, data=hoje)
    titulos = [x.registro.item.titulo for x in estudo.para_continuar(ana)]
    assert titulos == ["Busuu", "Gemini", "Novo"]
    pagina = client.get(reverse("inicio")).content.decode()
    assert "Continuar" in pagina and "Começar agora: Busuu" in pagina
    assert "Continuar estudando" not in client.get(reverse("meus_itens")).content.decode()


def test_meta_semanal_de_pratica(client, logado):
    ana = logado("ana")
    g, _ = servicos.adicionar(ana, "https://g.org", titulo="Gemini", tipo="pratica",
                              status="estudando")
    servicos.atualizar_registro(ana, g.id, meta_semanal=3)
    hoje = timezone.localdate()
    segunda = hoje - timedelta(days=hoje.weekday())
    estudo.registrar_sessao(ana, g.id, 5, data=segunda)
    estudo.registrar_sessao(ana, g.id, 10, data=segunda)  # mesmo dia conta uma vez
    s = estudo.semanas([servicos.meu_registro(ana, g.id)], hoje)[g.id]
    assert s.feitos == 1 and s.meta == 3 and not s.cumprida
    # aparece na lista Hoje (e não no Continuar)
    html = client.get(reverse("inicio")).content.decode()
    # Numa segunda-feira, a sessão é de hoje e o hábito aparece como feito ("1/3").
    assert "Hábitos de hoje" in html and ("1 de 3 na semana" in html or "1/3 na semana" in html)
    assert "Continuar estudando" not in html  # com meta, fica só no Hoje
    item = client.get(reverse("editar_registro", args=[g.id])).content.decode()
    assert 'name="meta_semanal"' in item and "3× por semana" in item
    with pytest.raises(servicos.Invalido):
        servicos.atualizar_registro(ana, g.id, meta_semanal=9)


def test_forca_do_habito_sobe_e_cai_aos_poucos(logado):
    ana = logado("ana")
    g, _ = servicos.adicionar(ana, "https://g.org", titulo="Gemini", tipo="pratica")
    servicos.atualizar_registro(ana, g.id, meta_semanal=2)
    g = servicos.meu_registro(ana, g.id)
    hoje = timezone.localdate()
    segunda = hoje - timedelta(days=hoje.weekday())
    assert estudo.forca_do_habito(g, hoje).percentual == 0
    # 8 semanas cumprindo a meta (2 dias por semana)
    for s in range(1, 9):
        base = segunda - timedelta(weeks=s)
        estudo.registrar_sessao(ana, g.id, 10, data=base)
        estudo.registrar_sessao(ana, g.id, 10, data=base + timedelta(days=2))
    firme = estudo.forca_do_habito(g, hoje)
    assert firme.percentual >= 85 and firme.rotulo == "firme"
    # uma semana a mais sem praticar: cai, mas não zera
    caiu = estudo.forca_do_habito(g, hoje + timedelta(weeks=1))
    assert 55 <= caiu.percentual < firme.percentual
    # a semana atual incompleta não pune
    assert estudo.forca_do_habito(g, hoje).percentual == firme.percentual
    sem_meta, _ = servicos.adicionar(ana, "https://x.org", titulo="Livro")
    assert estudo.forca_do_habito(sem_meta) is None


def test_calendario_e_forca_na_pagina_da_pratica(client, logado):
    ana = logado("ana")
    g, _ = servicos.adicionar(ana, "https://g.org", titulo="Gemini", tipo="pratica")
    servicos.atualizar_registro(ana, g.id, meta_semanal=3)
    estudo.registrar_sessao(ana, g.id, 12)
    html = client.get(reverse("editar_registro", args=[g.id])).content.decode()
    assert "Força do hábito" in html and "Últimos 6 meses" in html and "dia em 6 meses" in html
    assert "Calendário deste item" in html


def test_anotar_durante_a_sessao_vira_a_nota(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://g.org", titulo="Gemini", tipo="pratica")
    t0 = timezone.now() - timedelta(minutes=20)
    estudo.iniciar_cronometro(ana, r.id, agora=t0)
    resp = client.post(reverse("anotar_cronometro"), {"nota": "phrasal verbs: give up"},
                       HTTP_X_SALVAMENTO="automatico")
    assert resp.json() == {"ok": True}
    html = client.get(reverse("meus_itens") + "?f=1").content.decode()
    assert "phrasal verbs: give up" in html  # rascunho na barra e no campo de Parar
    # parar sem mexer na nota usa o rascunho
    s = estudo.parar_cronometro(ana)
    assert s.nota == "phrasal verbs: give up"


def test_parar_congela_e_pergunta(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://g.org", titulo="Livro", tipo="livro")
    servicos.atualizar_registro(ana, r.id, total=300)
    estudo.iniciar_cronometro(ana, r.id, agora=timezone.now() - timedelta(minutes=25))
    estudo.anotar_cronometro(ana, "cap. 3\ncap. 4")
    client.post(reverse("pausar_cronometro"), {"acao": "encerrar"})
    c = estudo.cronometro_ativo(ana)
    assert c.pausado  # o tempo congelou
    html = client.get(reverse("meus_itens") + "?f=1").content.decode()
    assert 'name="minutos" min="1" max="720" value="25"' in html and "2 linhas anotadas" in html
    assert 'name="posicao"' in html and "▶ Continuar" in html and 'aria-label="Pausar"' not in html
    # desistir: volta a contar, sem painel
    client.post(reverse("pausar_cronometro"), {"acao": "retomar"})
    assert not estudo.cronometro_ativo(ana).pausado
    assert 'name="minutos"' not in client.get(reverse("meus_itens") + "?f=1").content.decode()
    # parar e salvar: nota vem das anotações, parei em entra no progresso
    client.post(reverse("pausar_cronometro"), {"acao": "encerrar"})
    client.post(reverse("parar_cronometro"), {"posicao": "40"})
    s = Sessao.objects.get()
    assert s.nota == "cap. 3\ncap. 4" and s.posicao == 40 and s.minutos == 25


def test_corrigir_minutos_ao_parar_e_editar_sessao(client, logado, criar_usuario):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://g.org", titulo="Livro", tipo="livro")
    estudo.iniciar_cronometro(ana, r.id, agora=timezone.now() - timedelta(hours=3))
    c = estudo.cronometro_ativo(ana)
    assert c.esquecido
    html = client.get(reverse("meus_itens") + "?f=1").content.decode()
    assert "Ligado há 3h" in html and 'class="cronometro esquecida"' in html  # amarelo: alerta
    client.post(reverse("pausar_cronometro"), {"acao": "encerrar"})
    client.post(reverse("parar_cronometro"), {"minutos": "40"})  # esqueceu ligado
    s = Sessao.objects.get()
    assert s.minutos == 40
    # editar depois: minutos, dia e anotações
    url = reverse("editar_sessao", args=[s.id])
    assert client.get(url).status_code == 200
    ontem = timezone.localdate() - timedelta(days=1)
    r2 = client.post(url, {"minutos": "35", "data": ontem.isoformat(), "nota": "cap. 2"})
    assert r2.status_code == 302
    s.refresh_from_db()
    assert (s.minutos, s.data, s.nota, s.inicio) == (35, ontem, "cap. 2", None)
    # validação e privacidade
    futuro = (timezone.localdate() + timedelta(days=2)).isoformat()
    assert "não pode ser no futuro" in client.post(
        url, {"minutos": "35", "data": futuro}).content.decode()
    client.force_login(criar_usuario("bia"))
    assert client.get(url).status_code == 404


def test_modo_foco(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://g.org", titulo="Livro", tipo="livro")
    client.post(reverse("iniciar_cronometro", args=[r.id]), {"foco": "1"})
    c = estudo.cronometro_ativo(ana)
    assert c.foco_minutos == 25 and c.foco_restante > 24 * 60
    html = client.get(reverse("meus_itens") + "?f=1").content.decode()
    assert "Bloco 1" in html and "Bloco 1" in html and "data-regressivo" in html
    # o bloco acaba: pausa de 5 ou mais 25
    c.inicio -= timedelta(minutes=26)
    c.save()
    html = client.get(reverse("meus_itens") + "?f=1").content.decode()
    assert "Bloco 1 concluído" in html and "Pausa de 5 min" in html
    client.post(reverse("pausar_cronometro"), {"acao": "pausar"})
    assert "volta em" in client.get(reverse("meus_itens") + "?f=1").content.decode()
    client.post(reverse("pausar_cronometro"), {"acao": "mais_foco"})
    c = estudo.cronometro_ativo(ana)
    assert not c.pausado and c.foco_minutos == 26 + 25 and c.foco_bloco == 2
    # a sessão grava só o tempo de foco
    s = estudo.parar_cronometro(ana)
    assert s.minutos == 26


def test_meta_do_habito_fica_na_aba_estudo(client, logado):
    ana = logado("ana")
    duo, _ = servicos.adicionar(ana, "https://duolingo.com", titulo="Duolingo", tipo="curso",
                                status="estudando")
    url = reverse("editar_registro", args=[duo.id])
    html = client.get(url).content.decode()
    assert "Meta: <strong>nenhuma</strong>" in html and html.count('name="meta_semanal"') == 1
    client.post(reverse("meta_do_habito", args=[duo.id]), {"meta_semanal": "7"})
    assert servicos.meu_registro(ana, duo.id).meta_semanal == 7
    # salvar as anotações (formulário grande) não apaga a meta
    client.post(url, {"status": "estudando", "visibilidade": "privado", "notas": "oi",
                      "medida": "paginas"})
    assert servicos.meu_registro(ana, duo.id).meta_semanal == 7
    estudo.registrar_sessao(ana, duo.id, 5)
    html = client.get(url).content.decode()
    assert "Meta: <strong>todo dia</strong>" in html and "Força do hábito" in html
    client.post(reverse("meta_do_habito", args=[duo.id]), {"meta_semanal": ""})
    assert servicos.meu_registro(ana, duo.id).meta_semanal is None
    client.post(reverse("meta_do_habito", args=[duo.id]), {"meta_semanal": "9"})
    assert servicos.meu_registro(ana, duo.id).meta_semanal is None


def test_lista_de_hoje_e_feito_sem_cronometro(client, logado, criar_usuario):
    ana = logado("ana")
    busuu, _ = servicos.adicionar(ana, "https://busuu.com", titulo="Busuu", tipo="pratica")
    duo, _ = servicos.adicionar(ana, "https://duolingo.com", titulo="Duolingo", tipo="pratica")
    servicos.adicionar(ana, "https://l.org", titulo="Livro sem meta")
    for r in (busuu, duo):
        servicos.atualizar_registro(ana, r.id, meta_semanal=7)
    estudo.registrar_sessao(ana, duo.id, 8)
    estudo.registrar_sessao(ana, busuu.id, 12, data=timezone.localdate() - timedelta(days=1))
    lista = estudo.do_dia(ana)
    assert [(d.registro.item.titulo, d.feito) for d in lista] == [("Busuu", False),
                                                                  ("Duolingo", True)]
    assert lista[0].ultimos_minutos == 12  # sugere o tempo da última vez
    html = client.get(reverse("inicio")).content.decode()
    hoje_html = html.split('aria-label="Hábitos de hoje"')[1].split("</section>")[0]
    assert "1 de 2" in html and "Já fiz hoje" in hoje_html and "Livro sem meta" not in hoje_html
    assert "+ 1 feito" in hoje_html  # os feitos viram uma linha
    r = client.post(reverse("feito_hoje", args=[busuu.id]),
                    {"minutos": "12", "next": "https://mal.example/"})
    assert r.url == reverse("meus_itens")
    assert all(d.feito for d in estudo.do_dia(ana))
    html = client.get(reverse("inicio")).content.decode()
    assert "tudo feito" in html and "2 hábitos feitos" in html
    # de outra pessoa: 404
    alheio, _ = servicos.adicionar(criar_usuario("bia"), "https://b.org", titulo="B")
    assert client.post(reverse("feito_hoje", args=[alheio.id]),
                       {"minutos": "5"}).status_code == 404


def test_anotacoes_da_sessao_em_markdown_e_diario(client, logado):
    from tracker import colecoes, exportar_md

    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://l.org", titulo="Livro", tipo="livro")
    servicos.atualizar_registro(ana, r.id, total=300, posicao=42)
    estudo.registrar_sessao(ana, r.id, 30, nota="> o mapa não é o território (p. 42)\n💡 ideia")
    estudo.registrar_sessao(ana, r.id, 10)
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Anotações das sessões" in html and "<blockquote>" in html
    assert "data-ref=" not in html  # sem cronômetro, os atalhos não aparecem aqui
    estudo.iniciar_cronometro(ana, r.id)
    html = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert 'data-ref="cap. 42"' in html and "Destaque</button>" in html  # livro web: capítulos
    c = colecoes.criar_colecao(ana, "Leituras")
    colecoes.adicionar_a_colecao(ana, c.id, r.id)
    md = exportar_md.colecao_markdown(c, ana)
    assert "**Anotações das sessões**" in md and "> o mapa não é o território" in md


def test_pagina_de_sessoes_dia_a_dia(client, logado, criar_usuario):
    ana = logado("ana")
    a, _ = servicos.adicionar(ana, "https://a.org", titulo="Livro A", tipo="livro")
    b, _ = servicos.adicionar(ana, "https://b.org", titulo="Prática B", tipo="pratica")
    hoje = timezone.localdate()
    estudo.registrar_sessao(ana, a.id, 40, nota="> trecho bom")
    estudo.registrar_sessao(ana, b.id, 20, data=hoje - timedelta(days=1))
    estudo.registrar_sessao(ana, b.id, 15, data=hoje - timedelta(days=20))
    url = reverse("sessoes")
    html = client.get(url).content.decode()
    assert "Hoje" in html and "Ontem" in html and "Livro A" in html and "Prática B" in html
    assert "trecho bom" in html and "1h no período" in html  # 20 dias atrás fica de fora
    assert "35 min" in client.get(f"{url}?periodo=mes&item={b.id}").content.decode()
    client.force_login(criar_usuario("bia"))
    assert client.get(f"{url}?item={a.id}").status_code == 404


def test_caderno_diario_geral(client, logado):
    from datetime import timedelta

    from django.utils import timezone

    from tracker import diario

    u = logado("ana")
    hoje = timezone.localdate()
    a, _ = servicos.adicionar(u, "https://a.org", titulo="Designing Data", tipo="livro")
    b, _ = servicos.adicionar(u, "https://b.org", titulo="Busuu", tipo="pratica")
    estudo.registrar_sessao(u, a.id, 40, hoje - timedelta(days=1),
                            nota="Replicação.\n💡 log de eventos\n❓ quorum com 2 réplicas?")
    estudo.registrar_sessao(u, b.id, 10, hoje)  # sem nota: não entra
    estudo.registrar_sessao(u, b.id, 5, hoje - timedelta(days=200), nota="antiga")
    entradas = diario.do_usuario(u)
    assert [e.sessao.registro.item.titulo for e in entradas] == ["Designing Data", "Busuu"]
    html = client.get(reverse("caderno")).content.decode()
    assert "Caderno" in html and "quorum com 2 réplicas?" in html and "mais-cartao" in html
    assert "antiga" in client.get(reverse("caderno"), {"periodo": ""}).content.decode()
    assert "antiga" not in client.get(reverse("caderno"), {"periodo": "90"}).content.decode()
    duvidas = client.get(reverse("caderno"), {"ver": "duvidas"}).content.decode()
    assert "quorum" in duvidas and "log de eventos" not in duvidas
    # → cartão já vem com a fonte
    r = client.get(reverse("novo_cartao"), {"text": "quorum com 2 réplicas?", "item": a.id})
    assert r.context["form"].initial["registro"] == a.id
    # Início mostra a última anotação
    inicio = client.get(reverse("inicio")).content.decode()
    assert "Ontem você anotou em" in inicio and "Designing Data" in inicio
    md = client.get(reverse("caderno_md")).content.decode()
    assert md.startswith("# Diário") and "### Designing Data · 40 min" in md


def test_editar_nota_pelo_caderno_volta_ao_caderno(client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, "https://a.org", titulo="A", tipo="livro")
    s = estudo.registrar_sessao(u, r.id, 20, nota="primeira ideia")
    html = client.get(reverse("caderno")).content.decode()
    assert 'class="editar-nota"' in html and f"/sessoes/{s.id}/" in html
    volta = reverse("caderno") + f"#s{s.id}"
    pagina = client.get(reverse("editar_sessao", args=[s.id]), {"next": volta})
    assert f'value="{volta}"' in pagina.content.decode()
    resp = client.post(reverse("editar_sessao", args=[s.id]),
                       {"minutos": "20", "data": s.data.isoformat(), "nota": "ideia revista",
                        "next": volta})
    assert resp.url == volta
    s.refresh_from_db()
    assert s.nota == "ideia revista"


def test_referencia_do_trecho_so_pagina_ou_capitulo():
    """% e seções não viram referência; página ou capítulo só acima de zero (ADR 0065)."""
    from types import SimpleNamespace

    from tracker.templatetags.tracker_extras import ref_curta

    def r(unidade):
        return SimpleNamespace(unidade=unidade)

    assert ref_curta(r("páginas"), 42) == "p. 42"
    assert ref_curta(r("capítulos"), "3") == "cap. 3"
    for unidade, pos in (("páginas", 0), ("páginas", None), ("%", 35), ("seções", 159),
                         ("minutos", 12), ("páginas", "")):
        assert ref_curta(r(unidade), pos) == ""


def test_cronometro_tem_link_do_item(client, logado):
    """↗ na barra abre o site ou app do item; sem link, não aparece (ADR 0066)."""
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://www.duolingo.com", titulo="Duolingo", tipo="pratica")
    estudo.iniciar_cronometro(ana, r.id)
    html = client.get(reverse("inicio")).content.decode()
    assert 'class="abrir-externo" href="https://www.duolingo.com"' in html
    estudo.parar_cronometro(ana)
    sem, _ = servicos.adicionar(ana, "", titulo="Caderno de exercícios")
    estudo.iniciar_cronometro(ana, sem.id)
    assert 'class="abrir-externo"' not in client.get(reverse("inicio")).content.decode()


def test_resumo_dos_habitos_em_palavras():
    """Linha dos hábitos no Progresso: cumpridos, ainda dá, não dá mais (revisão de 06/12)."""
    r = estudo.ResumoHabitos(total=4, no_ritmo=3, cumpridos=1)
    assert (r.cumpridos, r.ainda_da, r.nao_da_mais) == (1, 2, 1)
