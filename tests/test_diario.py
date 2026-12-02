from django.urls import reverse

from tracker import diario, estudo, servicos


def test_separa_trechos_ideias_e_duvidas():
    b = diario.blocos("> linha 1\n> linha 2 (p. 3)\n\n💡 uma ideia\n❓ uma dúvida\ntexto livre")
    assert [(x.tipo, x.texto) for x in b] == [
        ("trecho", "linha 1\nlinha 2 (p. 3)"), ("ideia", "uma ideia"),
        ("duvida", "uma dúvida"), ("texto", "texto livre")]


def test_pagina_do_diario_filtros_e_md(client, logado, criar_usuario):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://l.org", titulo="Livro Bom", tipo="livro")
    estudo.registrar_sessao(ana, r.id, 30, nota="> citação A (p. 1)\n💡 ideia A")
    estudo.registrar_sessao(ana, r.id, 20, nota="❓ dúvida B")
    url = reverse("diario", args=[r.id])
    html = client.get(url).content.decode()
    assert "citação A" in html and "dúvida B" in html and "❝ Trechos <span>1</span>" in html
    item = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "📖 Diário de leitura (2 anotações)" in item
    trechos = client.get(url + "?ver=trechos").content.decode()
    assert "citação A" in trechos and "dúvida B" not in trechos
    md = client.get(reverse("diario_md", args=[r.id]))
    assert md["Content-Type"].startswith("text/markdown")
    assert "# Diário: Livro Bom" in md.content.decode()
    client.force_login(criar_usuario("bia"))
    assert client.get(url).status_code == 404
