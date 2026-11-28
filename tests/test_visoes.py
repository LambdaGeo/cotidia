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
