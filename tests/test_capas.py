"""Capas (ADR 0044, 0100): gerada por padrão; oficial pelo ISBN, que dá a cor da lombada."""

import io

from django.urls import reverse
from PIL import Image

from tracker import capas, servicos
from tracker.models import Item


def _imagem(cor=(200, 30, 30), tamanho=(1200, 900), formato="JPEG") -> bytes:
    saida = io.BytesIO()
    Image.new("RGB", tamanho, cor).save(saida, formato)
    return saida.getvalue()


def test_processar_corta_em_2_por_3_e_recusa_o_que_nao_e_imagem():
    webp = capas.processar(_imagem())
    img = Image.open(io.BytesIO(webp))
    assert (img.format, img.size) == ("WEBP", (300, 450)) and len(webp) < 60_000
    try:
        capas.processar(b"nao sou imagem")
    except servicos.Invalido as e:
        assert "não é uma imagem" in str(e)
    else:
        raise AssertionError("deveria recusar")


def test_sem_foto_pessoal(client, logado):
    """A foto pessoal saiu (ADR 0100): nem a tela de trocar capa nem a rota da imagem."""
    from django.urls import NoReverseMatch

    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://livro.org", titulo="Meu livro", tipo="livro")
    for nome in ("trocar_capa", "capa_registro"):
        try:
            reverse(nome, args=[r.id])
        except NoReverseMatch:
            pass
        else:
            raise AssertionError(nome)
    assert not hasattr(r, "capa") and r.capa_url == ""
    pagina = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "Trocar capa" not in pagina and "Buscar capa oficial" not in pagina  # sem ISBN


def test_capa_oficial_pelo_isbn_ao_cadastrar_da_a_cor_da_lombada(client, logado, monkeypatch):
    chamadas = []
    monkeypatch.setattr(capas, "baixar_openlibrary",
                        lambda isbn: chamadas.append(isbn) or _imagem((20, 90, 160)))
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "978-85-7522-805-0")
    item = Item.objects.get(id=r.item_id)
    assert item.capa and chamadas == [item.isbn]
    r.refresh_from_db()
    assert r.capa_url.startswith(reverse("capa_item", args=[item.id]))
    assert client.get(reverse("capa_item", args=[item.id])).status_code == 200
    # a lombada da Lista usa a cor da capa, não a foto em miniatura
    assert item.cor_capa.startswith("#")
    lista = client.get(reverse("meus_itens") + "?f=1&visao=lista").content.decode()
    assert f"--capa:{item.cor_capa}" in lista and 'registro-lombada foto' not in lista
    estante = client.get(reverse("meus_itens") + "?f=1&visao=estante").content.decode()
    assert r.capa_url in estante  # a Estante continua mostrando a frente
    # já tem capa: o menu não oferece buscar de novo
    assert "Buscar capa oficial" not in client.get(
        reverse("editar_registro", args=[r.id])).content.decode()


def test_buscar_capa_oficial_depois(client, logado, monkeypatch):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "978-85-7522-805-0")  # conftest: Open Library sem capa
    editar = reverse("editar_registro", args=[r.id])
    assert "Buscar capa oficial" in client.get(editar).content.decode()
    url = reverse("buscar_capa_oficial", args=[r.id])
    assert client.get(url).status_code == 405
    assert "Não achamos" in client.post(url, follow=True).content.decode()
    monkeypatch.setattr(capas, "baixar_openlibrary", lambda isbn: _imagem((240, 240, 240)))
    client.post(url)
    item = Item.objects.get(id=r.item_id)
    assert item.capa and item.cor_capa


def test_cor_da_lombada_pega_a_cor_que_mais_ocupa_e_escurece_as_claras():
    capa = Image.new("RGB", (300, 450), (13, 92, 99))
    capa.paste((250, 250, 250), (0, 0, 300, 100))  # faixa clara menor
    buf = io.BytesIO()
    capa.save(buf, "PNG")
    cor = capas.cor_da_lombada(buf.getvalue())
    rgb = tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))
    assert all(abs(a - b) <= 8 for a, b in zip(rgb, (13, 92, 99), strict=True)), cor
    for clara in ((255, 255, 255), (255, 230, 0), (0, 200, 230)):
        cor = capas.cor_da_lombada(_imagem(clara))
        rgb = tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))
        assert capas.contraste_com_branco(rgb) >= capas.CONTRASTE_MINIMO, (clara, cor)
    assert capas.cor_da_lombada(b"nada") == ""


def test_lombada_sem_capa_usa_a_cor_do_titulo():
    from tracker.templatetags.tracker_extras import cor_capa, cor_lombada

    item = Item(titulo="Livro sem capa")
    assert cor_lombada(item) == cor_capa("Livro sem capa")
    item.cor_capa = "#123456"
    assert cor_lombada(item) == "#123456"


def test_logo_quadrado_vai_inteiro_sobre_a_cor_da_borda():
    import io

    from PIL import Image

    from tracker.capas import processar

    logo = Image.new("RGB", (256, 256), (20, 100, 230))  # fundo azul
    logo.paste((255, 0, 0), (40, 40, 216, 216))  # desenho vermelho que ia ser cortado
    buf = io.BytesIO()
    logo.save(buf, "PNG")
    capa = Image.open(io.BytesIO(processar(buf.getvalue()))).convert("RGB")
    assert capa.size == (300, 450)
    r, g, b = capa.getpixel((150, 5))  # em cima: a cor da borda, sem faixa preta
    assert b > 180 and r < 60
    # o desenho vermelho aparece inteiro (bordas esquerda e direita dele)
    linha = [capa.getpixel((x, 210)) for x in range(300)]
    vermelhos = [x for x, (r, g, b) in enumerate(linha) if r > 200 and b < 80]
    assert vermelhos and vermelhos[0] > 30 and vermelhos[-1] < 270


def test_forma_da_lombada_pelo_tipo(client, logado):
    """ADR 0102: livro encadernado, artigo folha, palestra estojo, prática espiral."""
    from tracker.templatetags.tracker_extras import forma_lombada

    assert forma_lombada(Item(tipo="livro")) == "" and forma_lombada(Item(tipo="tese")) == ""
    assert forma_lombada(Item(tipo="artigo")) == "forma-folha"
    assert forma_lombada(Item(tipo="podcast")) == "forma-estojo"
    assert forma_lombada(Item(tipo="repositorio")) == "forma-espiral"
    assert forma_lombada(Item(tipo="outro")) == "forma-simples"
    ana = logado("ana")
    servicos.adicionar(ana, "https://palestra.org/x", titulo="Simple Made Easy", tipo="palestra")
    lista = client.get(reverse("meus_itens") + "?f=1").content.decode()
    assert 'class="registro-lombada forma-estojo"' in lista


def test_frente_da_capa_tem_a_forma_do_tipo(client, logado):
    """ADR 0104: a capa gerada na Estante leva a mesma classe de forma da lombada."""
    ana = logado("ana")
    servicos.adicionar(ana, "https://artigo.org/x", titulo="Why FP Matters", tipo="artigo")
    servicos.adicionar(ana, "https://livro.org/y", titulo="SICP", tipo="livro")
    estante = client.get(reverse("meus_itens") + "?f=1&visao=estante").content.decode()
    assert 'class="capa forma-folha"' in estante
    assert 'class="capa"' in estante  # livro continua encadernado, sem classe
