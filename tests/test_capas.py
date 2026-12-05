"""Capas (ADR 0044): gerada por padrão; oficial pelo ISBN; pessoal por foto ou galeria."""

import io

from django.core.files.uploadedfile import SimpleUploadedFile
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


def test_capa_pessoal_so_o_dono_ve_e_volta_a_gerada(client, logado, criar_usuario):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://livro.org", titulo="Meu livro", tipo="livro")
    url = reverse("trocar_capa", args=[r.id])
    assert "capa gerada" in client.get(url).content.decode()
    client.post(url, {"acao": "enviar",
                      "imagem": SimpleUploadedFile("foto.jpg", _imagem(), "image/jpeg")})
    r.refresh_from_db()
    assert r.capa and r.capa_url.startswith(reverse("capa_registro", args=[r.id]))
    resp = client.get(reverse("capa_registro", args=[r.id]))
    assert resp.status_code == 200 and resp["Content-Type"] == "image/webp"
    assert r.capa_url in client.get(reverse("meus_itens") + "?f=1&visao=estante").content.decode()
    # outra pessoa não vê a capa pessoal
    client.logout()
    client.force_login(criar_usuario("bia"))
    assert client.get(reverse("capa_registro", args=[r.id])).status_code == 404
    client.force_login(ana)
    caminho = r.capa.path
    client.post(url, {"acao": "remover"})
    r.refresh_from_db()
    assert not r.capa and r.capa_url == ""
    import os
    assert not os.path.exists(caminho)  # o arquivo antigo sai do disco
    erro = client.post(url, {"acao": "enviar",
                             "imagem": SimpleUploadedFile("x.jpg", b"texto", "image/jpeg")},
                       follow=True)
    assert "não é uma imagem" in erro.content.decode()


def test_capa_oficial_pelo_isbn_ao_cadastrar(client, logado, monkeypatch):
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
    # a capa pessoal vence a oficial; remover a pessoal volta à oficial
    url = reverse("trocar_capa", args=[r.id])
    client.post(url, {"acao": "enviar",
                      "imagem": SimpleUploadedFile("f.png", _imagem(formato="PNG"), "image/png")})
    r.refresh_from_db()
    assert r.capa_url.startswith(reverse("capa_registro", args=[r.id]))
    assert "Voltar à capa oficial" in client.get(url).content.decode()
    client.post(url, {"acao": "oficial"})
    r.refresh_from_db()
    assert not r.capa and r.capa_url.startswith(reverse("capa_item", args=[item.id]))


def test_capa_por_link_baixa_imagem_ou_og_image_e_bloqueia_rede_interna(client, logado,
                                                                         monkeypatch):
    respostas = {
        "https://loja.example/livro": (200, {"content-type": "text/html"},
                                       b'<meta property="og:image" content="/capa.jpg">'),
        "https://loja.example/capa.jpg": (200, {"content-type": "image/jpeg"}, _imagem()),
        "https://curto.example/x": (302, {"location": "https://loja.example/capa.jpg"}, b""),
        "https://mal.example/x": (302, {"location": "http://169.254.169.254/latest"}, b""),
        "https://texto.example/a.txt": (200, {"content-type": "text/plain"}, b"oi"),
    }
    monkeypatch.setattr(capas, "_requisitar", lambda url: respostas[url])
    monkeypatch.setattr(capas, "endereco_publico",
                        lambda host: host.endswith(".example"))
    assert len(capas.baixar_imagem("https://loja.example/livro")) > 1000  # via og:image
    assert len(capas.baixar_imagem("https://curto.example/x")) > 1000  # redirecionamento
    for url, erro in [("https://mal.example/x", "não é permitido"),
                      ("http://localhost:8000/admin", "não é permitido"),
                      ("file:///etc/passwd", "http(s)"),
                      ("https://texto.example/a.txt", "não é de uma imagem")]:
        try:
            capas.baixar_imagem(url)
        except servicos.Invalido as e:
            assert erro in str(e), (url, e)
        else:
            raise AssertionError(url)
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://livro.org", titulo="L", tipo="livro")
    client.post(reverse("trocar_capa", args=[r.id]),
                {"acao": "link", "url": "https://loja.example/livro"})
    r.refresh_from_db()
    assert r.capa


def test_endereco_publico_recusa_rede_interna():
    for host in ("localhost", "127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254",
                 "100.64.0.1", "::1", ""):
        assert not capas.endereco_publico(host), host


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
