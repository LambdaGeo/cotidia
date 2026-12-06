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
    assert "citação A" in html and "dúvida B" in html and "Destaques <span>1</span>" in html
    item = client.get(reverse("editar_registro", args=[r.id])).content.decode()
    assert "📖 Diário de leitura (2 anotações)" in item
    trechos = client.get(url + "?ver=trechos").content.decode()
    assert "citação A" in trechos and "dúvida B" not in trechos
    md = client.get(reverse("diario_md", args=[r.id]))
    assert md["Content-Type"].startswith("text/markdown")
    assert "# Diário: Livro Bom" in md.content.decode()
    client.force_login(criar_usuario("bia"))
    assert client.get(url).status_code == 404


def test_todo_bloco_vira_cartao_em_todo_lugar(client, logado):
    """"+ cartão" em destaque, ideia, dúvida e texto livre, no Caderno e no item (ADR 0067)."""
    from urllib.parse import quote

    from django.urls import reverse

    from tracker import estudo, servicos

    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://busuu.com", titulo="Busuu", tipo="pratica")
    estudo.registrar_sessao(ana, r.id, 10,
                            nota="Substantivos abstratos são incontáveis\n💡 ideia X")
    alvo = f"?text={quote('Substantivos abstratos são incontáveis')}"
    for url in (reverse("caderno"), reverse("diario", args=[r.id]),
                reverse("caderno") + "?ver=ideias", reverse("diario", args=[r.id]) + "?ver=ideias"):
        html = client.get(url).content.decode()
        assert "+ cartão" in html and 'class="icone-nota"' in html, url
        assert '<span class="icone" aria-hidden="true">💡' not in html
    assert alvo in client.get(reverse("caderno")).content.decode()
    assert alvo in client.get(reverse("diario", args=[r.id])).content.decode()


def test_cartao_da_selecao_leva_o_bloco_como_exemplo(client, logado):
    from django.urls import reverse

    logado("ana")
    frase = "Substantivos abstratos são incontáveis"
    html = client.get(reverse("novo_cartao"),
                      {"text": "incontáveis", "exemplo": frase}).content.decode()
    assert 'value="incontáveis"' in html and f"{frase}</textarea>" in html


def test_texto_longo_oferece_usar_tudo_na_frente(client, logado):
    """Texto longo vai para o exemplo, com "usar tudo na frente" se couber (ADR 0067, adendo)."""
    from django.urls import reverse

    logado("ana")
    longo = "In order to become an excellent programmer, " * 6
    html = client.get(reverse("novo_cartao"), {"text": longo}).content.decode()
    assert "O texto é longo" in html and 'id="tudo-na-frente"' in html
    html = client.get(reverse("novo_cartao"), {"text": longo * 3}).content.decode()
    assert "O texto é longo" in html and 'id="tudo-na-frente"' not in html  # passa de 500
