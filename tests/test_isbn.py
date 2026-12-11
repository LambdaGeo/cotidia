"""Livros pelo ISBN e progresso de e-books (ADR 0025)."""

import pytest
from django.urls import reverse

from tracker import colecoes, estudo, isbn, servicos
from tracker.models import Item

PYTHON = "9788575228050"  # Pense em Python (Novatec), no falso de conftest


@pytest.mark.parametrize("texto,esperado", [
    ("978-85-7522-805-0", PYTHON),
    ("ISBN 978 85 7522 805 0", PYTHON),
    ("isbn:9788575228050", PYTHON),
    ("0-13-235088-2", "9780132350884"),  # ISBN-10 vira 13
    ("013235088X", None),  # dígito verificador errado
    ("9788575228051", None),
    ("12345", None),
    ("10.1016/j.cageo.2020.104500", None),  # DOI não é ISBN
    ("https://exemplo.org/978-85-7522-805-0", None),
])
def test_normalizar_isbn(texto, esperado):
    assert isbn.normalizar_isbn(texto) == esperado


def test_isbn_preenche_o_livro_e_sugere_o_total(criar_usuario):
    u = criar_usuario("ana")
    r, criado = servicos.adicionar(u, "978-85-7522-805-0")
    i = r.item
    assert criado and (i.titulo, i.tipo, i.ano, i.isbn) == ("Pense em Python", "livro", 2016,
                                                           PYTHON)
    assert i.autores == "Allen B. Downey" and i.onde.nome == "Novatec"
    assert i.paginas_total == 312 and r.total == 312  # o progresso já nasce com o total
    bia = criar_usuario("bia")
    r2, _ = servicos.adicionar(bia, "ISBN 9788575228050")
    assert r2.item_id == i.id and r2.total == 312 and Item.objects.count() == 1


def test_isbn_desconhecido_pede_titulo(criar_usuario):
    u = criar_usuario("ana")
    with pytest.raises(servicos.Invalido, match="Não encontrei o ISBN 9780132350884"):
        servicos.adicionar(u, "0132350882")
    r, _ = servicos.adicionar(u, "0132350882", titulo="Clean Code")
    assert r.item.isbn == "9780132350884" and r.item.tipo == "livro"
    assert r.item.url == "https://openlibrary.org/isbn/9780132350884"


def test_fontes_se_completam(monkeypatch):
    monkeypatch.setattr(isbn, "buscar_open_library",
                        lambda c: isbn.Livro("Título", [("Ana", "Lima")], ano=2020))
    monkeypatch.setattr(isbn, "buscar_google_books",
                        lambda c: isbn.Livro("Outro", [], "Editora X", 2021, 250))
    livro = isbn.buscar_livro(PYTHON)
    assert (livro.titulo, livro.autores, livro.editora, livro.ano, livro.paginas_total) == (
        "Título", [("Ana", "Lima")], "Editora X", 2020, 250)


def test_bibtex_e_edicao_com_isbn(client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, PYTHON)
    c = colecoes.criar_colecao(u, "Leituras")
    colecoes.adicionar_a_colecao(u, c.id, r.id)
    assert f"isbn = {{{PYTHON}}}" in colecoes.bibtex(c, u)
    url = reverse("editar_item", args=[r.item_id])
    base = {"titulo": "Pense em Python", "tipo": "livro", "autores": "Downey, Allen B.",
            "onde": "Novatec", "onde_categoria": "editora", "paginas_total": "320"}
    resposta = client.post(url, {**base, "isbn": "123"})
    assert "ISBN inválido" in resposta.content.decode()
    client.post(url, {**base, "isbn": "0-13-235088-2"})
    r.item.refresh_from_db()
    assert r.item.isbn == "9780132350884" and r.item.paginas_total == 320


def test_ebook_em_porcentagem(criar_usuario):
    u = criar_usuario("ana")
    r, _ = servicos.adicionar(u, "", titulo="Kindle", tipo="livro")
    r = servicos.atualizar_registro(u, r.id, medida="percentual", total=999, posicao=40,
                                    status="estudando")
    assert (r.total, r.unidade, r.progresso_texto, r.percentual) == (100, "%", "40%", 40)
    assert r.quantidade(60) == "60%"
    estudo.registrar_sessao(u, r.id, 30, posicao=55)
    r.refresh_from_db()
    assert r.progresso_texto == "55%"
    r = servicos.atualizar_registro(u, r.id, medida="posicoes", total=5400, posicao=2100)
    assert r.progresso_texto == "2100 de 5400 posições"
    with pytest.raises(servicos.Invalido):
        servicos.atualizar_registro(u, r.id, medida="paginas-de-ouro")


def test_porcentagem_sem_e_book_no_rotulo():
    from tracker.models import Medida
    assert Medida.PERCENTUAL.label == "porcentagem"


def test_formulario_de_registro_com_medida(client, logado):
    u = logado("ana")
    r, _ = servicos.adicionar(u, "", titulo="Kindle", tipo="livro")
    url = reverse("editar_registro", args=[r.id])
    client.post(reverse("progresso_do_item", args=[r.id]),
                {"medida": "percentual", "posicao": "35", "total": ""})
    r.refresh_from_db()
    assert (r.medida, r.total, r.posicao) == ("percentual", 100, 35)
    html = client.get(url).content.decode()
    assert "35%</span>" in html and "E-book no Kindle ou no Play Livros" in html


def test_unidade_padrao_para_livro_na_web(criar_usuario):
    u = criar_usuario("ana")
    web, _ = servicos.adicionar(u, "https://allendowney.github.io/ThinkPython/",
                                titulo="Think Python", tipo="livro")
    assert web.unidade == "capítulos"
    impresso, _ = servicos.adicionar(u, PYTHON)  # ISBN e páginas: continua em páginas
    assert impresso.unidade == "páginas"
    doc, _ = servicos.adicionar(u, "https://docs.djangoproject.com/", titulo="Django",
                                tipo="documentacao")
    assert doc.unidade == "seções"
    r = servicos.atualizar_registro(u, web.id, medida="secoes")
    assert r.unidade == "seções"  # a escolha da pessoa sempre vence


def test_isbn_nao_encontrado_volta_com_o_isbn_no_formulario(client, logado, monkeypatch):
    from django.urls import reverse

    from tracker import isbn

    monkeypatch.setattr(isbn, "buscar_isbn", lambda numero: None)
    logado("ana")
    r = client.post(reverse("adicionar"), {"doi_ou_url": "9780131103627", "titulo": "",
                                           "status": "quero_estudar", "visibilidade": "privado"})
    assert r.url == reverse("meus_itens") + "?doi_ou_url=9780131103627#novo"
    assert 'value="9780131103627"' in client.get(r.url).content.decode()
