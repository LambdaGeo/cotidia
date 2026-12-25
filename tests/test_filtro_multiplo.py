"""Filtro da Biblioteca com escolha múltipla (ADR 0130): Tipo, Status e Visibilidade marcam e
desmarcam; nada marcado num grupo mostra todos; o painel do celular tem Mostrar e Limpar."""
import re

import pytest

from tracker import servicos


def _novo(client, titulo, tipo="outro", status="estudando", visibilidade="privado", **extra):
    dados = {"doi_ou_url": "", "titulo": titulo, "tipo": tipo, "autores": "", "status": status,
             "visibilidade": visibilidade, "topicos": ""}
    dados.update(extra)
    return client.post("/meus/adicionar/", dados)


@pytest.fixture
def biblioteca(logado, client, settings):
    settings.RECURSOS = {**settings.RECURSOS, "social": True}
    u = logado("sergio")
    _novo(client, "Livro lido", "livro", visibilidade="publico")
    _novo(client, "Artigo lido", "artigo")
    _novo(client, "Curso parado", "curso", status="pausado")
    _novo(client, "Podcast na fila", "podcast", status="quero_estudar")
    _novo(client, "Tese minha", "tese", producao="on")
    client.get("/meus/?f=1")  # consome os avisos de "adicionado", que trazem os títulos
    return u


def _lista(client, query):
    html = client.get(f"/meus/?f=1&{query}").content.decode()
    return html, {t for t in ("Livro lido", "Artigo lido", "Curso parado", "Podcast na fila",
                               "Tese minha") if t in html}


def test_artigos_e_livros_juntos(client, biblioteca):
    html, vistos = _lista(client, "tipo=artigo&tipo=livro")
    assert vistos == {"Livro lido", "Artigo lido"}
    assert '<span class="ativo">Artigos + Livros</span>' in html \
        or '<span class="ativo">Livros + Artigos</span>' in html


def test_dois_status_juntos(client, biblioteca):
    _, vistos = _lista(client, "status=estudando&status=pausado")
    assert vistos == {"Livro lido", "Artigo lido", "Curso parado", "Tese minha"}


def test_grupos_somam_entre_si(client, biblioteca):
    _, vistos = _lista(client, "tipo=artigo&tipo=livro&tipo=curso&status=pausado")
    assert vistos == {"Curso parado"}


def test_nada_marcado_mostra_tudo_e_publicos_mais_privados_tambem(client, biblioteca):
    _, todos = _lista(client, "")
    assert len(todos) == 5
    _, ambos = _lista(client, "vis=publico&vis=privado")
    assert ambos == todos
    _, publicos = _lista(client, "vis=publico")
    assert publicos == {"Livro lido"}


def test_valor_estranho_e_ignorado(client, biblioteca):
    _, vistos = _lista(client, "tipo=nada&status=xyz&vis=talvez")
    assert len(vistos) == 5


def test_sem_todos_nem_tudo_no_painel(client, biblioteca):
    html, _ = _lista(client, "")
    painel = html[html.index('class="painel painel-filtro filtro-form"'):html.index("</details>",
                  html.index('class="painel painel-filtro filtro-form"'))]
    assert 'value=""' not in painel.replace('name="produzindo" value=""', "")
    assert ">Todos <" not in painel and ">Tudo <" not in painel
    assert 'type="checkbox" name="tipo"' in painel and ">Mostrar</button>" in painel
    assert "Nada marcado num grupo mostra todos." not in painel  # adendo: tudo começa marcado
    assert ">Limpar</a>" not in painel  # só aparece com filtro


def test_limpar_aparece_com_filtro_e_desmarca_tudo(client, biblioteca):
    html, _ = _lista(client, "tipo=livro&produzindo=0")
    m = re.search(r'<a href="([^"]+)">Limpar</a>', html)
    assert m
    destino = m.group(1).replace("&amp;", "&")
    assert "tipo=" not in destino and "produzindo=" not in destino
    assert "Limpar filtros" in html  # e no computador


def test_resumo_com_tres_ou_mais_vira_contagem(client, biblioteca):
    html, _ = _lista(client, "tipo=artigo&tipo=livro&tipo=curso&status=estudando")
    assert '<span class="ativo">3\u00a0tipos · Em andamento</span>' in html


def test_ficha_do_computador_marca_e_desmarca(client, biblioteca):
    html, _ = _lista(client, "tipo=livro")
    faixa = html[html.index('class="faixa faixa-tipos"'):html.index("</nav>",
                 html.index('class="faixa faixa-tipos"'))]
    links = dict(re.findall(r'href="\?([^"]+)"[^>]*>(\w+) <span>', faixa))
    assert "tipo=livro" not in links  # o Livros marcado sai ao tocar de novo
    artigos = next(q for q, rotulo in links.items() if rotulo == "Artigos").replace("&amp;", "&")
    assert "tipo=livro" in artigos and "tipo=artigo" in artigos
    assert 'aria-pressed="true">Livros' in faixa


def test_chave_de_producao_do_formulario(client, biblioteca):
    """Ligado, o formulário manda "0" e "" e vale o último; desligado, só "0"."""
    _, ligado = _lista(client, "produzindo=0&produzindo=")
    assert "Tese minha" in ligado
    _, desligado = _lista(client, "produzindo=0")
    assert "Tese minha" not in desligado


def test_lembra_varios_valores(client, biblioteca):
    client.get("/meus/?f=1&tipo=artigo&tipo=livro&produzindo=0&produzindo=")
    volta = client.get("/meus/")
    assert volta.status_code == 302
    local = volta["Location"]
    assert "tipo=artigo" in local and "tipo=livro" in local and "produzindo" not in local


def test_filtro_lembrado_do_formato_antigo(client, biblioteca):
    sessao = client.session
    sessao["filtro_itens"] = {"tipo": "livro", "status": "estudando"}
    sessao.save()
    volta = client.get("/meus/")
    assert volta.status_code == 302 and "tipo=livro" in volta["Location"]
    assert "Artigo lido" not in client.get(volta["Location"]).content.decode()


def test_busca_mantem_os_valores_marcados(client, biblioteca):
    html, _ = _lista(client, "tipo=artigo&tipo=livro&status=estudando")
    form = html[html.index('class="filtros busca-campos"'):]
    assert '<input type="hidden" name="tipo" value="artigo">' in form
    assert '<input type="hidden" name="tipo" value="livro">' in form


def test_servico_aceita_listas(biblioteca):
    titulos = {r.item.titulo for r in servicos.meus_registros(
        biblioteca, tipo=["artigo", "livro"], status=["estudando"])}
    assert titulos == {"Livro lido", "Artigo lido"}
