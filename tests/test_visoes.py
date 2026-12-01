import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import colecoes, servicos
from tracker.models import Sessao, Status


@pytest.fixture
def itens(logado):
    ana = logado("ana")
    a, _ = servicos.adicionar(ana, DOI_TOMLIN, status=Status.CONCLUIDO)
    b, _ = servicos.adicionar(ana, "https://x.org/b", titulo="Banco de dados",
                              status=Status.ESTUDANDO)
    c, _ = servicos.adicionar(ana, "https://x.org/c", titulo="Compiladores",
                              status=Status.QUERO_ESTUDAR)
    servicos.atualizar_registro(ana, a.id, avaliacao=5)
    servicos.atualizar_registro(ana, c.id, avaliacao=3)
    Sessao.objects.create(usuario=ana, registro=b, data="2026-11-20", minutos=90)
    Sessao.objects.create(usuario=ana, registro=b, data="2026-11-21", minutos=30)
    Sessao.objects.create(usuario=ana, registro=c, data="2026-11-21", minutos=40)
    return ana, a, b, c


def _titulos(ana, ordem):
    qs = servicos.ordenar(servicos.meus_registros(ana), ordem)
    return [r.item.titulo[:5] for r in qs]


def test_ordenacoes(itens):
    ana, *_ = itens
    assert _titulos(ana, "titulo") == ["Banco", "Compi", "Geogr"]
    assert _titulos(ana, "-tempo") == ["Banco", "Compi", "Geogr"]  # 120, 40, 0
    assert _titulos(ana, "-avaliacao") == ["Geogr", "Compi", "Banco"]  # sem nota por último
    assert _titulos(ana, "status") == ["Banco", "Compi", "Geogr"]  # estudando, quero, concluído
    assert _titulos(ana, "; DROP TABLE") == _titulos(ana, None)  # desconhecido: ignorado


def test_tempo_soma_sem_duplicar_com_filtro_de_topico(itens):
    ana, _, b, _ = itens
    servicos.definir_topicos(b, ["sql", "dados"])
    r = servicos.meus_registros(ana, topico="sql").get()
    assert r.tempo == 120


def test_tabela_e_lembrada(client, itens):
    ana, *_ = itens
    html = client.get(reverse("meus_itens") + "?visao=tabela&ordem=-tempo").content.decode()
    assert '<table class="dados">' in html and "2h00" in html
    html = html[html.index('<table class="dados">'):]  # depois do bloco Continuar
    assert html.index("Banco de dados") < html.index("Compiladores")
    # sem parâmetro, a última escolha vale
    assert '<table class="dados">' in client.get(reverse("meus_itens")).content.decode()
    assert servicos.perfil_de(ana).visoes == {"meus": "tabela"}
    client.get(reverse("meus_itens") + "?visao=cards")
    assert '<table class="dados">' not in client.get(reverse("meus_itens")).content.decode()


def test_visao_invalida_nao_e_salva(client, itens):
    ana, *_ = itens
    client.get(reverse("meus_itens") + "?visao=<script>")
    assert servicos.perfil_de(ana).visoes == {}


def test_tabela_da_colecao(client, itens, criar_usuario):
    ana, a, b, _ = itens
    c = colecoes.criar_colecao(ana, "Artigo", "projeto", visibilidade="publico")
    s = colecoes.criar_secao(ana, c.id, "Introdução")
    colecoes.adicionar_a_colecao(ana, c.id, a.id, "base teórica", secao_id=s.id)
    html = client.get(reverse("colecao", args=[c.id]) + "?visao=tabela").content.decode()
    assert '<table class="dados">' in html and "Introdução" in html and "base teórica" in html
    assert servicos.perfil_de(ana).visoes == {f"colecao:{c.id}": "tabela"}
    # visitante pode ver em tabela, mas nada é salvo para ele nem para a dona
    client.logout()
    html = client.get(reverse("colecao", args=[c.id]) + "?visao=tabela").content.decode()
    assert '<table class="dados">' in html and "Banco de dados" not in html


def test_kanban_meus_itens(client, itens):
    ana, a, b, c = itens
    html = client.get(reverse("meus_itens") + "?visao=kanban&status=concluido").content.decode()
    assert "data-kanban" in html
    html = html[html.index("data-kanban"):]  # depois do bloco Continuar
    # status da URL é ignorado no kanban: todos os itens aparecem nas colunas
    assert "Banco de dados" in html and "Compiladores" in html
    assert html.index('data-valor="estudando"') < html.index("Banco de dados")


def test_mover_status_por_formulario_e_por_fetch(client, itens):
    ana, a, b, c = itens
    r = client.post(reverse("mudar_status", args=[b.id]),
                    {"status": "pausado", "next": "/meus/?visao=kanban"})
    assert r.status_code == 302 and r.url == "/meus/?visao=kanban"
    b.refresh_from_db()
    assert b.status == "pausado"
    r = client.post(reverse("mudar_status", args=[b.id]), {"status": "concluido"},
                    HTTP_X_REQUESTED_WITH="fetch")
    assert r.status_code == 204
    b.refresh_from_db()
    assert b.status == "concluido"
    assert client.post(reverse("mudar_status", args=[b.id]),
                       {"status": "inventado"}).status_code == 400


def test_nao_move_cartao_alheio(client, itens, criar_usuario):
    ana, a, b, c = itens
    col = colecoes.criar_colecao(ana, "P", "projeto")
    e = colecoes.adicionar_a_colecao(ana, col.id, a.id)
    client.force_login(criar_usuario("bia"))
    assert client.post(reverse("mudar_status", args=[b.id]),
                       {"status": "abandonado"}).status_code == 404
    assert client.post(reverse("mudar_situacao", args=[e.id]),
                       {"situacao": "descartada"}).status_code == 404
    b.refresh_from_db()
    e.refresh_from_db()
    assert b.status == "estudando" and e.situacao == "avaliando"


def test_kanban_do_projeto_por_situacao(client, itens):
    ana, a, b, _ = itens
    col = colecoes.criar_colecao(ana, "Artigo", "projeto")
    ea = colecoes.adicionar_a_colecao(ana, col.id, a.id)
    colecoes.adicionar_a_colecao(ana, col.id, b.id)
    client.post(reverse("mudar_situacao", args=[ea.id]), {"situacao": "em_uso"},
                HTTP_X_REQUESTED_WITH="fetch")
    html = client.get(reverse("colecao", args=[col.id]) + "?visao=kanban").content.decode()
    assert 'data-valor="avaliando"' in html and 'data-valor="em_uso"' in html
    em_uso = html.index('data-valor="em_uso"')
    assert html.index("Banco de dados") < em_uso < html.index("Geographic")


def test_kanban_publico_nao_tem_controles(client, itens):
    ana, a, *_ = itens
    servicos.atualizar_registro(ana, a.id, visibilidade="publico")
    col = colecoes.criar_colecao(ana, "T", "trilha", visibilidade="publico")
    colecoes.adicionar_a_colecao(ana, col.id, a.id)
    client.logout()
    html = client.get(reverse("colecao", args=[col.id]) + "?visao=kanban").content.decode()
    assert "data-kanban" in html and "Geographic" in html
    assert "mover para" not in html and 'draggable="true"' not in html
