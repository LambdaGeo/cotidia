"""Adendo à ADR 0130: as fichas do filtro começam marcadas, desmarcar esconde, e um grupo sem
nada marcado não mostra nada. "Mostrar" conta os itens; a lista vazia oferece Limpar filtros."""
import re
from urllib.parse import parse_qs, urlparse

import pytest

from tests.test_filtro_multiplo import _lista, _novo  # noqa: F401  (fixture abaixo)


@pytest.fixture
def biblioteca(logado, client, settings):
    settings.RECURSOS = {**settings.RECURSOS, "social": True}
    u = logado("sergio")
    _novo(client, "Livro lido", "livro", visibilidade="publico")
    _novo(client, "Artigo lido", "artigo")
    _novo(client, "Curso parado", "curso", status="pausado")
    _novo(client, "Podcast na fila", "podcast", status="quero_estudar")
    _novo(client, "Tese minha", "tese", producao="on")
    client.get("/meus/?f=1")
    return u


def _painel(html):
    i = html.index('class="painel painel-filtro filtro-form"')
    return html[i:html.index("</details>", i)]


def test_sem_filtro_todas_as_fichas_marcadas(client, biblioteca):
    html, vistos = _lista(client, "")
    assert len(vistos) == 5
    painel = _painel(html)
    caixas = re.findall(r'<input type="checkbox" name="(?:tipo|status|vis)"[^>]*>', painel)
    assert caixas and all("checked" in c for c in caixas)
    faixa = html.split('class="barra-lista"')[0].split("faixa-tipos")[1]
    assert 'aria-pressed="false"' not in faixa
    assert "Desmarcar todos" in painel


def test_grupo_sem_nada_marcado_nao_mostra_nada(client, biblioteca):
    html, vistos = _lista(client, "tipo=nenhum")
    assert vistos == set()
    assert '<span class="ativo">Nenhum tipo</span>' in html
    assert "Nenhum item com esses filtros." in html and ">Limpar filtros</a>" in html
    assert "Sua lista está vazia" not in html
    assert '<details class="cartao adicionar via-fab" id="novo" >' in html  # quadro fechado


def _envio(client, query):
    r = client.get(f"/meus/?f=1&{query}")
    assert r.status_code == 302
    return parse_qs(urlparse(r["Location"]).query)


def test_formulario_todas_marcadas_vira_todos(client, biblioteca):
    q = _envio(client, "opcoes_tipo=livro,artigo,curso&tipo=livro&tipo=artigo&tipo=curso")
    assert "tipo" not in q and not any(k.startswith("opcoes_") for k in q)


def test_formulario_nenhuma_marcada_vira_nenhum(client, biblioteca):
    assert _envio(client, "opcoes_status=estudando,pausado")["status"] == ["nenhum"]


def test_formulario_algumas_marcadas(client, biblioteca):
    assert _envio(client, "opcoes_tipo=livro,artigo,curso&tipo=artigo")["tipo"] == ["artigo"]


def test_ficha_do_computador_desmarca_a_partir_de_todas(client, biblioteca):
    html, _ = _lista(client, "")
    faixa = html.split('class="faixa faixa-tipos"')[1].split("</nav>")[0]
    link = re.search(r'href="([^"]+)"[^>]*>Livros', faixa).group(1).replace("&amp;", "&")
    tipos = parse_qs(urlparse(link).query)["tipo"]
    assert "livro" not in tipos and {"artigo", "curso", "podcast", "tese"} <= set(tipos)
    _, vistos = _lista(client, urlparse(link).query)
    assert "Livro lido" not in vistos and len(vistos) == 4


def test_desmarcar_todos_do_computador_e_marcar_de_novo(client, biblioteca):
    html, _ = _lista(client, "")
    faixa = html.split('class="faixa faixa-tipos"')[1].split("</nav>")[0]
    link = re.search(r'class="todas-fichas" href="([^"]+)">Desmarcar todos', faixa).group(1)
    assert "tipo=nenhum" in link
    html, _ = _lista(client, "tipo=nenhum")
    faixa = html.split('class="faixa faixa-tipos"')[1].split("</nav>")[0]
    assert ">Marcar todos</a>" in faixa


def test_limpar_tira_tambem_a_busca(client, biblioteca):
    html, _ = _lista(client, "tipo=livro&q=lido")
    limpar = re.search(r'<a href="([^"]+)">Limpar</a>', html).group(1)
    assert "q=" not in limpar and "tipo=" not in limpar


def test_universo_para_contar_sem_titulos(client, biblioteca):
    html, _ = _lista(client, "")
    dados = html.split('id="universo-filtro"')[1].split("</script>")[0]
    assert "livro" in dados and "Livro lido" not in dados
