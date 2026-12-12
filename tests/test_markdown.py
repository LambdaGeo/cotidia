"""Markdown nas notas (ADR 0020): formatação útil sem abrir brecha de XSS."""

import pytest
from conftest import DOI_TOMLIN
from django.urls import reverse

from tracker import colecoes, servicos
from tracker.markdown import renderizar, resumo


def _tags(html: str) -> list[tuple[str, list[tuple[str, str]]]]:
    from html.parser import HTMLParser

    achadas = []

    class Coletor(HTMLParser):
        def handle_starttag(self, tag, attrs):
            achadas.append((tag, attrs))

    Coletor().feed(html)
    return achadas


def test_formatacao_basica():
    html = renderizar("**negrito** e *itálico*\n\n- um\n- dois\n\n`código`")
    assert "<strong>negrito</strong>" in html and "<em>itálico</em>" in html
    assert "<li>um</li>" in html and "<code>código</code>" in html


def test_checklist_tabela_e_quebra_de_linha():
    html = renderizar("- [x] cap. 1\n- [ ] cap. 2\n\n| a | b |\n|---|---|\n| 1 | 2 |")
    assert 'type="checkbox"' in html and "checked" in html and "disabled" in html
    assert "<table>" in html and "<td>1</td>" in html
    # nota antiga em texto puro: a quebra simples continua sendo quebra
    assert "<br>" in renderizar("linha 1\nlinha 2")


@pytest.mark.parametrize("ataque", [
    "<script>alert(1)</script>",
    '<img src=x onerror="alert(1)">',
    "<a href=\"javascript:alert(1)\">x</a>",
    "[clique](javascript:alert(1))",
    "[clique](data:text/html;base64,PHNjcmlwdD4=)",
    '<div onclick="alert(1)">x</div>',
    "<iframe src='https://mal.example'></iframe>",
    '<input type="text" value="x">',
])
def test_nada_executavel_passa(ataque):
    """O ataque pode aparecer como TEXTO escapado; o que não pode é virar tag ou atributo."""
    tags = _tags(renderizar(ataque))
    for nome, atributos in tags:
        assert nome in {"p", "a", "br"}, (ataque, nome)
        for chave, valor in atributos:
            assert not chave.startswith("on"), (ataque, chave)
            if chave == "href":
                assert valor.startswith(("http://", "https://", "mailto:")), (ataque, valor)


def test_imagens_nao_sao_carregadas():
    html = renderizar("![diagrama](https://exemplo.org/a.png)")
    assert "<img" not in html


def test_links_http_ganham_rel_seguro():
    html = renderizar("[doc](https://docs.djangoproject.com)")
    assert 'href="https://docs.djangoproject.com"' in html
    assert "noopener" in html and "nofollow" in html


def test_resumo_em_texto_puro():
    texto = "## Ideias\n\n**Operadores focais** são a parte mais útil.\n\n- ver cap. 3"
    r = resumo(texto, 60)
    assert "**" not in r and "#" not in r and "<" not in r
    assert r.startswith("Ideias Operadores focais") and len(r) <= 60


def test_previa_exige_login_e_sanitiza(client, logado):
    url = reverse("previa_markdown")
    assert client.post(url, {"texto": "**x**"}).status_code == 302  # para o login
    logado("ana")
    r = client.post(url, {"texto": "**x** <script>alert(1)</script>"})
    assert r.status_code == 200
    corpo = r.content.decode()
    assert "<strong>x</strong>" in corpo and "<script" not in corpo


def test_nota_resumida_na_biblioteca_e_fora_do_perfil_e_do_feed(client, criar_usuario):
    # A nota é sempre privada (ADR 0105): resumida, sem formatação, só na Biblioteca do dono.
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN, visibilidade="publico")
    servicos.atualizar_registro(ana, r.id, notas="**Operadores focais**\n\n<script>x</script>")
    perfil = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "Operadores focais" not in perfil and "<script>x" not in perfil
    bia = criar_usuario("bia")
    servicos.seguir(bia, "ana")
    client.force_login(bia)
    assert "Operadores focais" not in client.get(reverse("feed")).content.decode()
    client.force_login(ana)
    biblioteca = client.get(reverse("meus_itens")).content.decode()
    assert "Operadores focais" in biblioteca and "<strong>Operadores" not in biblioteca
    assert "<script>x" not in biblioteca


def test_nota_de_contexto_na_colecao(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, DOI_TOMLIN)
    c = colecoes.criar_colecao(ana, "Artigo")
    colecoes.adicionar_a_colecao(ana, c.id, r.id, nota="usar na **seção 2**")
    html = client.get(reverse("colecao", args=[c.id]) + "?visao=cards").content.decode()
    assert "<strong>seção 2</strong>" in html
    tabela = client.get(reverse("colecao", args=[c.id]) + "?visao=tabela").content.decode()
    assert "usar na seção 2" in tabela
