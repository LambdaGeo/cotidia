"""Importar em lote de outros apps (ADR 0132): BibTeX, RIS, Goodreads, StoryGraph e Anki."""

import datetime as dt
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from tracker import cartoes, importar_outros, portabilidade, servicos
from tracker.models import Cartao, Item, Registro, Status

DADOS = Path(__file__).parent / "dados" / "importar"

BIB = r"""
@string{gi = "GeoInformatica"}
@comment{Zotero}
@article{camara2000,
  title = {{SPRING}: Integrating remote sensing and {GIS} by object-oriented data modelling},
  author = {C{\^a}mara, Gilberto and Souza, Ricardo Cartaxo Modesto and Freitas, U. M.},
  journal = gi,
  year = {1996},
  volume = {20}, number = "3", pages = {395--403},
  doi = {https://doi.org/10.1016/0097-8493(96)00008-8},
  keywords = {GIS; remote sensing, Modelagem},
  note = {Ler a seção 3}
}
@book{tomlin1990,
  title = "Geographic Information Systems and Cartographic Modeling",
  author = "Tomlin, C. Dana",
  publisher = {Prentice Hall}, year = 1990, isbn = {978-85-7522-805-0}
}
@phdthesis{costa2010,
  title = {Integra\c{c}\~ao de modelos},
  author = {Sérgio Souza Costa},
  school = {INPE}, year = {2010}
}
@inproceedings{x,
  title = {A paper at a conference},
  author = {Doe, Jane and others},
  booktitle = {Proceedings of GeoInfo}, year = {2021}
}
@misc{semtitulo, author = {Ninguém}}
@article{repetido, title = {SPRING again}, doi = {10.1016/0097-8493(96)00008-8}}
"""

RIS = """TY  - JOUR
TI  - Open data in Brazil
AU  - Costa, Sérgio Souza
AU  - Lima, José Renato
PY  - 2026
JO  - REMUNOM
DO  - 10.66104/n1rrqz66
KW  - open data
KW  - LAI
N1  - <p>Nota do <b>Zotero</b></p>
ER  -

TY  - BOOK
TI  - Pense em Python
AU  - Downey, Allen B.
PB  - Novatec
SN  - 9788575228050
PY  - 2016
ER  -

TY  - CHAP
TI  - Um capítulo
AU  - Fulano, Beltrano
T2  - Um livro editado
SP  - 10
EP  - 20
ER  -
"""

GOODREADS = (DADOS / "goodreads_library_export.csv").read_text(encoding="utf-8")

STORYGRAPH = (DADOS / "storygraph.csv").read_text(encoding="utf-8")

ANKI = """#separator:tab
#html:true
#tags column:3
house\tcasa<br><i>The house is big.</i>\tenglish vocab
to look forward to\testar ansioso por\tenglish phrasal_verbs
{{c1::Brasília}} é a capital do Brasil\t\tgeografia
house\trepetida\t
"""


@pytest.fixture
def ana(criar_usuario):
    return criar_usuario("ana")


def _importar(usuario, texto, status=None):
    formato, dados = importar_outros.ler(texto.encode())
    if status:
        dados = importar_outros.com_status(dados, status)
    return formato, portabilidade.importar(usuario, dados)


@pytest.mark.parametrize("texto, formato", [
    (BIB, "bibtex"), (RIS, "ris"), (GOODREADS, "goodreads"), (STORYGRAPH, "storygraph"),
    (ANKI, "anki"), ('{"formato": "academic-tracker", "versao": 1}', "json"),
])
def test_reconhece_o_formato_pelo_conteudo(texto, formato):
    assert importar_outros.detectar(texto) == formato


def test_formato_desconhecido_explica_o_que_aceita():
    with pytest.raises(portabilidade.ArquivoInvalido, match="BibTeX"):
        importar_outros.ler(b"uma linha qualquer sem nada")


def test_bibtex_tipos_autores_acentos_e_topicos(ana):
    formato, resumo = _importar(ana, BIB)
    assert formato == "bibtex"
    assert resumo.registros_novos == 4
    assert any("sem título" in a for a in resumo.avisos)
    assert any("repetida" in a for a in resumo.avisos)

    artigo = Item.objects.get(doi="10.1016/0097-8493(96)00008-8")
    assert artigo.tipo == "artigo" and artigo.ano == 1996
    assert artigo.titulo.startswith("SPRING: Integrating remote sensing and GIS")
    assert artigo.onde.nome == "GeoInformatica" and artigo.onde.categoria == "periodico"
    assert (artigo.volume, artigo.numero, artigo.paginas) == ("20", "3", "395-403")
    assert artigo.lista_autores[0].sobrenome == "Câmara"
    r = Registro.objects.get(usuario=ana, item=artigo)
    assert r.status == Status.QUERO_ESTUDAR and r.visibilidade == "privado"
    assert sorted(t.nome for t in r.topicos.all()) == ["gis", "modelagem", "remote sensing"]
    assert r.notas == "Ler a seção 3"

    livro = Item.objects.get(isbn="9788575228050")
    assert livro.tipo == "livro" and livro.editora.nome == "Prentice Hall"
    tese = Item.objects.get(titulo="Integração de modelos")
    assert (tese.tipo, tese.grau, tese.onde.nome) == ("tese", "doutorado", "INPE")
    cap = Item.objects.get(titulo="A paper at a conference")
    assert cap.tipo == "capitulo" and cap.titulo_obra == "Proceedings of GeoInfo"
    assert [a.sobrenome for a in cap.lista_autores] == ["Doe"]


def test_bibtex_com_status_escolhido_sem_inventar_data(ana):
    _importar(ana, BIB, status=Status.CONCLUIDO)
    regs = Registro.objects.filter(usuario=ana)
    assert {r.status for r in regs} == {Status.CONCLUIDO}
    assert all(r.concluido_em is None for r in regs)


def test_ris(ana):
    formato, resumo = _importar(ana, RIS)
    assert formato == "ris" and resumo.registros_novos == 3
    artigo = Item.objects.get(doi="10.66104/n1rrqz66")
    assert artigo.onde.nome == "REMUNOM" and artigo.ano == 2026
    assert [a.sobrenome for a in artigo.lista_autores] == ["Costa", "Lima"]
    r = Registro.objects.get(usuario=ana, item=artigo)
    assert r.notas == "Nota do Zotero"
    assert sorted(t.nome for t in r.topicos.all()) == ["lai", "open data"]
    assert Item.objects.get(isbn="9788575228050").tipo == "livro"
    cap = Item.objects.get(titulo="Um capítulo")
    assert (cap.tipo, cap.titulo_obra, cap.paginas) == ("capitulo", "Um livro editado", "10-20")


def test_goodreads_estantes_viram_status(ana):
    formato, resumo = _importar(ana, GOODREADS)
    assert formato == "goodreads" and resumo.registros_novos == 3
    dom = Registro.objects.get(usuario=ana, item__titulo="Dom Casmurro")
    assert dom.status == Status.CONCLUIDO and dom.avaliacao == 5
    assert dom.concluido_em == dt.date(2024, 3, 10) and dom.total == dom.posicao == 256
    assert dom.notas == "Releitura ótima\nCapitu!\n\nanotação privada"
    assert [t.nome for t in dom.topicos.all()] == ["classicos"]
    assert dom.item.isbn == "9788525406958" and dom.item.ano == 1899
    assert dom.criado_em.date() == dt.date(2024, 1, 2)
    cortico = Registro.objects.get(usuario=ana, item__titulo="O Cortiço")
    assert cortico.status == Status.QUERO_ESTUDAR and cortico.avaliacao is None
    largado = Registro.objects.get(usuario=ana, item__titulo="Livro largado")
    assert (largado.status, largado.arquivado) == (Status.PAUSADO, True)


def test_storygraph(ana):
    _, resumo = _importar(ana, STORYGRAPH)
    assert resumo.registros_novos == 3
    hail = Registro.objects.get(usuario=ana, item__titulo="Project Hail Mary")
    assert hail.status == Status.CONCLUIDO and hail.avaliacao == 5  # 4,5 estrelas sobe
    assert (hail.iniciado_em, hail.concluido_em) == (dt.date(2024, 2, 1), dt.date(2024, 2, 20))
    assert sorted(t.nome for t in hail.topicos.all()) == ["favoritos", "ficção científica"]
    klara = Registro.objects.get(usuario=ana, item__titulo="Klara and the Sun")
    assert klara.status == Status.ESTUDANDO
    assert Registro.objects.get(usuario=ana, item__titulo="Paused Book").status == "pausado"


def test_anki_cartoes_com_etiquetas_e_lacunas(ana):
    formato, resumo = _importar(ana, ANKI)
    assert formato == "anki" and resumo.cartoes_novos == 3 and resumo.registros_novos == 0
    casa = Cartao.objects.get(usuario=ana, frente="house")
    assert casa.verso == "casa\nThe house is big."
    assert sorted(t.nome for t in casa.topicos.all()) == ["english", "vocab"]
    assert casa.registro is None and casa.proxima_revisao is None
    lacuna = Cartao.objects.get(usuario=ana, frente="[…] é a capital do Brasil")
    assert lacuna.verso == "Brasília é a capital do Brasil"
    assert any("repetida" in a for a in resumo.avisos)


def test_anki_exportado_pelo_proprio_cotidia_volta(ana, criar_usuario):
    cartoes.guardar(ana, "rdf", "Resource Description Framework", "Um *exemplo*",
                    topicos=["web semântica"])
    texto = cartoes.para_anki(Cartao.objects.filter(usuario=ana))
    bia = criar_usuario("bia")
    _, resumo = _importar(bia, texto)
    assert resumo.cartoes_novos == 1
    c = Cartao.objects.get(usuario=bia)
    assert c.frente == "rdf" and c.verso.startswith("Resource Description Framework")
    assert [t.nome for t in c.topicos.all()] == ["web semântica"]


def test_importar_duas_vezes_so_acrescenta(ana):
    _importar(ana, BIB)
    _importar(ana, GOODREADS)
    _importar(ana, ANKI)
    _, r1 = _importar(ana, BIB)
    _, r2 = _importar(ana, GOODREADS)
    _, r3 = _importar(ana, ANKI)
    assert r1.registros_novos == r2.registros_novos == r3.cartoes_novos == 0
    assert r1.registros_existentes == 4 and r3.cartoes_existentes == 3


def test_casa_com_o_catalogo_pelo_titulo_e_autor(ana, criar_usuario):
    bia = criar_usuario("bia")
    r, _ = servicos.adicionar(bia, "", titulo="O Cortiço", tipo="livro",
                              autores=["Azevedo, Aluísio"], visibilidade="publico")
    antes = Item.objects.count()
    _, resumo = _importar(ana, GOODREADS)
    assert Registro.objects.get(usuario=ana, item__titulo="O Cortiço").item_id == r.item_id
    assert Item.objects.count() == antes + 2 and resumo.itens_novos == 2


def test_nao_casa_com_obra_privada_de_outra_pessoa(ana, criar_usuario):
    """Avaliação de segurança de 25/12/2026: a obra que só existe na lista privada de outra
    pessoa não casa pelo título. Antes, a prévia contava que ela existia ("1 ainda não estava
    no catálogo" sumia) e a importação dava a obra a quem chutou o título."""
    bia = criar_usuario("bia")
    r, _ = servicos.adicionar(bia, "", titulo="O Cortiço", tipo="livro",
                              autores=["Azevedo, Aluísio"], visibilidade="privado")
    antes = Item.objects.count()
    _, resumo = _importar(ana, GOODREADS)
    assert Registro.objects.get(usuario=ana, item__titulo="O Cortiço").item_id != r.item_id
    assert Item.objects.count() == antes + 3 and resumo.itens_novos == 3


def test_mesmo_titulo_de_outro_autor_e_outra_obra(ana, criar_usuario):
    bia = criar_usuario("bia")
    servicos.adicionar(bia, "", titulo="O Cortiço", tipo="livro", autores=["Outro, Autor"])
    _importar(ana, GOODREADS)
    assert Item.objects.filter(titulo="O Cortiço").count() == 2


def test_backup_json_nao_casa_pelo_titulo(ana, criar_usuario):
    bia = criar_usuario("bia")
    servicos.adicionar(bia, "", titulo="Sem DOI", tipo="livro", autores=["Silva, Ana"])
    dados = {"formato": "academic-tracker", "versao": 1,
             "itens": [{"ref": "i1", "titulo": "Sem DOI", "tipo": "livro",
                        "autores": [{"nome": "Ana", "sobrenome": "Silva"}]}],
             "registros": [{"item": "i1"}]}
    portabilidade.importar(ana, dados)
    assert Item.objects.filter(titulo="Sem DOI").count() == 2


def test_previa_nao_grava_e_confirmar_grava(client, logado):
    ana = logado("ana")
    arquivo = SimpleUploadedFile("biblioteca.bib", BIB.encode(), "application/x-bibtex")
    r = client.post(reverse("importar"), {"arquivo": arquivo})
    assert r.status_code == 200
    html = r.content.decode()
    assert "Arquivo em BibTeX" in html and "Os itens novos entram como" in html
    assert "Integração de modelos" in html
    assert not Registro.objects.filter(usuario=ana).exists()
    r = client.post(reverse("confirmar_importacao"), {"status": "estudando"})
    assert r.status_code == 302 and r.url == reverse("meus_itens")
    assert Registro.objects.filter(usuario=ana, status="estudando").count() == 4


def test_tela_do_anki_vai_para_os_cartoes(client, logado):
    ana = logado("ana")
    arquivo = SimpleUploadedFile("deck.txt", ANKI.encode(), "text/plain")
    r = client.post(reverse("importar"), {"arquivo": arquivo})
    html = r.content.decode()
    assert "Cartões do Anki em texto" in html and "3</strong> cartões novos" in html
    assert "entram como" not in html
    r = client.post(reverse("confirmar_importacao"))
    assert r.url == reverse("cartoes") and Cartao.objects.filter(usuario=ana).count() == 3


def test_manter_visibilidade_nao_vale_para_outros_apps(client, logado):
    ana = logado("ana")
    arquivo = SimpleUploadedFile("goodreads.csv", GOODREADS.encode(), "text/csv")
    client.post(reverse("importar"), {"arquivo": arquivo, "manter_visibilidade": "on"})
    client.post(reverse("confirmar_importacao"))
    assert set(Registro.objects.filter(usuario=ana).values_list("visibilidade", flat=True)) \
        == {"privado"}


def test_bibtex_em_latin1(ana):
    texto = "@book{a, title = {Introdução}, author = {Silva, João}}"
    formato, dados = importar_outros.ler(texto.encode("latin-1"))
    assert dados["itens"][0]["titulo"] == "Introdução"


def test_url_que_nao_e_http_fica_de_fora(ana):
    _importar(ana, "@misc{a, title = {Página}, url = {javascript:alert(1)}}")
    assert Item.objects.get(titulo="Página").url == ""
