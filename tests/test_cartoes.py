"""Cartões (ADR 0027)."""

import pytest
from django.urls import reverse

from tracker import cartoes, portabilidade, servicos
from tracker.models import Cartao


def _conversa(u):
    r, _ = servicos.adicionar(u, "", titulo="Conversação com IA", tipo="outro")
    return r


def test_guardar_sem_duplicar(criar_usuario):
    u = criar_usuario("ana")
    r = _conversa(u)
    a = cartoes.guardar(u, "Break the ice", "quebrar o gelo", "He told a joke...",
                        registro_id=r.id, topicos=["Inglês", "expressões"])
    assert a.criado and [t.nome for t in a.cartao.topicos.all()] == ["expressões", "inglês"]
    b = cartoes.guardar(u, "  break   THE ice ", "outra coisa")
    assert not b.criado and b.cartao.id == a.cartao.id and b.cartao.verso == "quebrar o gelo"
    outra = criar_usuario("bia")
    assert cartoes.guardar(outra, "break the ice").criado  # cada pessoa tem os seus


def test_validacoes_e_privacidade(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    with pytest.raises(servicos.Invalido):
        cartoes.guardar(ana, "   ")
    r_bia = _conversa(bia)
    with pytest.raises(servicos.NaoEncontrado):  # não liga ao registro de outra pessoa
        cartoes.guardar(ana, "hello", registro_id=r_bia.id)
    c = cartoes.guardar(bia, "hello").cartao
    with pytest.raises(servicos.NaoEncontrado):
        cartoes.remover(ana, c.id)


def test_busca_e_filtros(criar_usuario):
    u = criar_usuario("ana")
    r = _conversa(u)
    cartoes.guardar(u, "break the ice", "quebrar o gelo", registro_id=r.id, topicos=["inglês"])
    cartoes.guardar(u, "map algebra", "álgebra de mapas", topicos=["gis"])
    assert [c.frente for c in cartoes.listar(u, "gelo")] == ["break the ice"]
    assert [c.frente for c in cartoes.listar(u, topico="gis")] == ["map algebra"]
    assert [c.frente for c in cartoes.listar(u, registro_id=r.id)] == ["break the ice"]


def test_exportar_para_anki(criar_usuario):
    u = criar_usuario("ana")
    r = _conversa(u)
    cartoes.guardar(u, "break the ice", "quebrar\no gelo", "He told\ta <joke>",
                    registro_id=r.id, referencia="lição 3", topicos=["inglês", "dia a dia"])
    txt = cartoes.para_anki(cartoes.listar(u))
    linhas = txt.splitlines()
    assert linhas[:3] == ["#separator:tab", "#html:true", "#tags column:3"]
    frente, verso, etiquetas = linhas[3].split("\t")
    assert frente == "break the ice" and etiquetas == "dia_a_dia inglês"
    assert verso.startswith("quebrar<br>o gelo<div><i>He told a &lt;joke&gt;</i></div>")
    assert "<small>Conversação com IA · lição 3</small>" in verso


def test_paginas(client, logado):
    u = logado("ana")
    r = _conversa(u)
    url = reverse("cartoes")
    assert "Ainda não há cartões" in client.get(url).content.decode()
    client.post(url, {"frente": "break the ice", "verso": "quebrar o gelo",
                      "registro": r.id, "topicos_texto": "inglês"})
    html = client.get(url).content.decode()
    assert "break the ice" in html and "Conversação com IA" in html
    # pela página do item
    pagina_item = reverse("editar_registro", args=[r.id])
    resposta = client.post(url, {"frente": "small talk", "registro": r.id,
                                 "next": pagina_item + "#cartoes"})
    assert resposta["Location"] == pagina_item + "#cartoes"
    assert "small talk" in client.get(pagina_item).content.decode()
    repetido = client.post(url, {"frente": "Small talk"}, follow=True)
    assert "Você já tinha um cartão" in repetido.content.decode()
    c = Cartao.objects.get(frente="small talk")
    client.post(reverse("editar_cartao", args=[c.id]), {"frente": "small talk",
                                                        "verso": "conversa fiada"})
    c.refresh_from_db()
    assert c.verso == "conversa fiada" and c.registro is None
    anki = client.get(reverse("cartoes_anki") + "?q=gelo")
    assert anki["Content-Disposition"].startswith("attachment")
    assert "break the ice" in anki.content.decode() and "small talk" not in anki.content.decode()
    client.post(reverse("remover_cartao", args=[c.id]))
    assert not Cartao.objects.filter(id=c.id).exists()


def test_cartao_de_outra_pessoa_e_404(client, logado, criar_usuario):
    logado("ana")
    c = cartoes.guardar(criar_usuario("bia"), "secret").cartao
    assert client.get(reverse("editar_cartao", args=[c.id])).status_code == 404
    assert client.post(reverse("remover_cartao", args=[c.id])).status_code == 404


def test_json_leva_os_cartoes(criar_usuario):
    u = criar_usuario("ana")
    r = _conversa(u)
    cartoes.guardar(u, "break the ice", "quebrar o gelo", registro_id=r.id, topicos=["inglês"])
    cartoes.guardar(u, "solto", "sem item")
    dados = portabilidade.exportar(u)
    bia = criar_usuario("bia")
    resumo = portabilidade.importar(bia, dados)
    assert resumo.cartoes_novos == 2
    c = Cartao.objects.get(usuario=bia, frente="break the ice")
    assert c.registro.item.titulo == "Conversação com IA" and c.verso == "quebrar o gelo"
    assert portabilidade.importar(bia, dados).cartoes_novos == 0  # não duplica


def test_modo_de_revisao(client, logado):
    import json
    import re

    u = logado("ana")
    r = _conversa(u)
    cartoes.guardar(u, "break the ice", "quebrar o gelo", "He told a joke.", registro_id=r.id,
                    topicos=["inglês"])
    cartoes.guardar(u, "map algebra", "álgebra de mapas", topicos=["gis"])
    html = client.get(reverse("revisar_cartoes") + "?topico=inglês").content.decode()
    dados = json.loads(re.search(r'id="dados-cartoes" type="application/json">(.*?)</script>',
                                 html, re.S).group(1))
    assert all(d.pop("id") for d in dados)
    assert dados == [{"frente": "<p>break the ice</p>\n", "verso": "<p>quebrar o gelo</p>\n",
                      "exemplo": "<p>He told a joke.</p>\n", "origem": "Conversação com IA"}]
    assert 'value="misturado"' in html
    vazio = client.get(reverse("revisar_cartoes") + "?q=nada-disso").content.decode()
    assert "Nenhum cartão para revisar" in vazio
    assert reverse("revisar_cartoes") in client.get(reverse("cartoes")).content.decode()


def test_revisao_escapa_html_dos_cartoes(client, logado):
    u = logado("ana")
    cartoes.guardar(u, "</script><script>alert(1)</script>", "x")
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert "<script>alert(1)" not in html  # json_script escapa < > &


def test_lista_de_cartoes_tem_botao_de_esconder_respostas(client, logado):
    # A resposta continua no HTML (sem JS aparece tudo); com JS a lista começa só com a frente.
    u = logado("ana")
    cartoes.guardar(u, "look forward to", "esperar ansiosamente")
    html = client.get(reverse("cartoes") + "?ver=todos").content.decode()
    assert "alternar-respostas" in html and "esperar ansiosamente" in html
    assert 'localStorage.getItem("at-respostas")' in html


def test_leitner_sabia_adia_e_nao_sabia_volta_hoje(criar_usuario):
    from datetime import timedelta

    from django.utils import timezone

    u, outro = criar_usuario("ana"), criar_usuario("bia")
    a = cartoes.guardar(u, "take off", "decolar").cartao
    b = cartoes.guardar(u, "give up", "desistir").cartao
    hoje = timezone.localdate()
    assert cartoes.para_hoje(u).count() == 2  # novos entram
    c = cartoes.responder(u, a.id, sabia=True)
    assert (c.caixa, c.proxima_revisao) == (1, hoje + timedelta(days=1))
    c = cartoes.responder(u, a.id, sabia=True)
    assert (c.caixa, c.proxima_revisao) == (2, hoje + timedelta(days=3))
    assert [x.id for x in cartoes.para_revisar(u)] == [b.id]
    c = cartoes.responder(u, a.id, sabia=False)
    assert (c.caixa, c.proxima_revisao) == (0, hoje)
    # o atrasado (vence hoje) vem antes do novo
    assert [x.id for x in cartoes.para_revisar(u)] == [a.id, b.id]
    for _ in range(10):
        c = cartoes.responder(u, b.id, sabia=True)
    assert c.caixa == len(cartoes.INTERVALOS)
    assert c.proxima_revisao == hoje + timedelta(days=cartoes.INTERVALOS[-1])
    with pytest.raises(servicos.NaoEncontrado):
        cartoes.responder(outro, a.id, sabia=True)


def test_revisao_por_dia_e_em_dia(client, logado):
    u = logado("ana")
    ids = [cartoes.guardar(u, f"frase {i}", "x").cartao.id for i in range(30)]
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert "Rodada de 20 dos 30 para hoje" in html and "Próxima rodada" in html
    r = client.post(reverse("responder_cartao"), {"id": ids[0], "sabia": "1"}).json()
    assert r["caixa"] == 1
    assert client.post(reverse("responder_cartao"), {"id": 99999, "sabia": "1"}).status_code == 404
    assert client.get(reverse("responder_cartao")).status_code == 405
    for i in ids[1:]:
        cartoes.responder(u, i, sabia=True)
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert "Em dia" in html and "Revisar mesmo assim" in html
    html = client.get(reverse("revisar_cartoes") + "?todos=1").content.decode()
    assert "dados-cartoes" in html
    assert "em dia" in client.get(reverse("cartoes")).content.decode()


def test_lista_de_cartoes_mostra_50_e_depois_mais(client, logado):
    u = logado("ana")
    for i in range(60):
        cartoes.guardar(u, f"frase {i}", "x")
    html = client.get(reverse("cartoes") + "?ver=todos").content.decode()
    assert html.count('class="cartao cartao-aprendido') == 50
    assert "50 de 60" in html and "n=100" in html and "60 para hoje" in html
    html = client.get(reverse("cartoes") + "?ver=todos&n=100").content.decode()
    assert html.count('class="cartao cartao-aprendido') == 60 and "Mostrar mais" not in html


def test_backup_leva_o_agendamento_dos_cartoes(criar_usuario):
    u, v = criar_usuario("ana"), criar_usuario("bia")
    c = cartoes.guardar(u, "take off", "decolar").cartao
    cartoes.responder(u, c.id, sabia=True)
    dados = portabilidade.exportar(u)
    assert dados["cartoes"][0]["caixa"] == 1
    portabilidade.importar(v, dados)
    novo = Cartao.objects.get(usuario=v)
    assert (novo.caixa, novo.proxima_revisao) == (1, Cartao.objects.get(pk=c.pk).proxima_revisao)


def test_compartilhar_texto_curto_vira_frente(client, logado):
    u = logado("ana")
    r = _conversa(u)
    url = reverse("novo_cartao")
    html = client.get(url, {"text": "Suppose they were aliens",
                            "url": "https://gemini.google.com/app/123"}).content.decode()
    assert "Suppose they were aliens</textarea>" in html and 'value="gemini.google.com"' in html
    # texto longo vai para o contexto; link no fim do texto vira a referência
    longo = "x " * 150 + "https://g.co/abc"
    html = client.get(url, {"text": longo}).content.decode()
    assert "foi para o contexto" in html and 'value="g.co"' in html
    resposta = client.post(url, {"frente": "suppose", "verso": "suponha", "registro": r.id,
                                 "popup": "1"})
    assert resposta.url.endswith("?salvo=1&popup=1")
    assert Cartao.objects.get(usuario=u).registro_id == r.id
    # o item fica lembrado para o próximo
    assert f'<option value="{r.id}" selected>' in client.get(url, {"text": "y"}).content.decode()


def test_manifesto_aceita_compartilhar_e_pagina_tem_favorito(client, logado):
    import json

    logado("ana")
    m = json.loads(client.get(reverse("manifesto")).content)
    assert m["share_target"]["action"] == reverse("novo_cartao")
    html = client.get(reverse("cartoes")).content.decode()
    assert "javascript:(()=&gt;" in html and "/cartoes/novo/?popup=1" in html


def test_grupos_por_topico_e_por_fonte(client, logado):
    u = logado("ana")
    busuu, _ = servicos.adicionar(u, "https://busuu.com", titulo="Busuu", tipo="pratica")
    servicos.atualizar_registro(u, busuu.id, topicos=["inglês"])
    # sem tópico informado, herda os do item
    c1 = cartoes.guardar(u, "look forward to", registro_id=busuu.id).cartao
    assert [t.nome for t in c1.topicos.all()] == ["inglês"]
    cartoes.guardar(u, "break the ice", topicos=["inglês", "expressões"])
    cartoes.guardar(u, "map algebra")
    g = {x.rotulo: (x.total, x.hoje) for x in cartoes.grupos(u)}
    assert g == {"inglês": (2, 2), "expressões": (1, 1), "sem tópico": (1, 1)}
    assert [x.rotulo for x in cartoes.grupos(u)][-1] == "sem tópico"
    f = {x.rotulo: x.total for x in cartoes.grupos(u, "fonte")}
    assert f == {"Busuu": 1, "sem fonte": 2}
    html = client.get(reverse("cartoes")).content.decode()
    assert "Revisar 2" in html and "agrupados por" in html
    # filtros especiais
    assert [c.frente for c in cartoes.listar(u, topico=cartoes.SEM_TOPICO)] == ["map algebra"]
    assert cartoes.listar(u, registro_id=cartoes.SEM).count() == 2
    r = client.get(reverse("cartoes"), {"topico": "-"})
    assert "sem tópico" in r.content.decode() and "map algebra" in r.content.decode()
    r = client.get(reverse("revisar_cartoes"), {"topico": "inglês"})
    assert r.context["total"] == 2


def test_revisar_escolhe_o_lado_de_cima(client, logado):
    u = logado("ana")
    cartoes.guardar(u, "take off", "decolar")
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert 'id="lado"' in html and 'value="misturado"' in html


def test_cartoes_em_lote(client, logado, criar_usuario):
    from tracker.models import Cartao

    u = logado("ana")
    a = cartoes.guardar(u, "take off").cartao
    b = cartoes.guardar(u, "break the ice").cartao
    alheio = cartoes.guardar(criar_usuario("bia"), "x").cartao
    html = client.get(reverse("cartoes"), {"topico": "-"}).content.decode()
    assert f'data-selecionavel="{a.id}"' in html and 'data-selecionar-todos' in html
    url = reverse("cartoes_em_lote")
    client.post(url, {"r": [a.id, b.id, alheio.id], "acao": "topico", "valor": "Inglês"})
    assert {t.nome for t in a.topicos.all()} == {"inglês"}
    assert not alheio.topicos.exists()
    pagina = client.post(url, {"r": [a.id, alheio.id], "acao": "remover"}).content.decode()
    assert "Apagar 1 cartão?" in pagina and Cartao.objects.filter(id=a.id).exists()
    client.post(url, {"r": [a.id, alheio.id], "acao": "remover", "confirmar": "1"})
    assert not Cartao.objects.filter(id=a.id).exists()
    assert Cartao.objects.filter(id=alheio.id).exists()


def test_cartao_com_markdown_varias_linhas_e_previa(client, logado):
    """ADR 0079: frente de várias linhas com Markdown; lista, revisão e prévia mostram a
    formatação, sanitizada."""
    u = logado("ana")
    frente = 'Translate using the *The…, the…* pattern:\n\n_"Quanto mais simples, melhor"_'
    cartoes.guardar(u, frente, "**The simpler**, the better.",
                    "- The **earlier** I wake up\n- <script>x</script>")
    lista = client.get(reverse("cartoes") + "?q=Translate").content.decode()
    assert "<em>The…, the…</em>" in lista and "<strong>earlier</strong>" in lista
    assert "<script>x</script>" not in lista
    previa = client.post(reverse("previa_cartao"), {"frente": "**oi**", "verso": "", "exemplo": ""})
    assert previa.json()["frente"].startswith("<p><strong>oi</strong>")
    pagina = client.get(reverse("novo_cartao")).content.decode()
    assert "data-previa-cartao" in pagina and 'name="frente"' in pagina


def test_rotulos_neutros_servem_para_qualquer_estudo(client, logado):
    """Frente, Resposta e Contexto, sem "significado" nem "exemplo" (ADR 0115)."""
    u = logado("ana")
    html = client.get(reverse("novo_cartao")).content.decode()
    assert ">Resposta</label>" in html and ">Contexto</label>" in html
    assert "Significado" not in html and "break the ice" not in html
    cartoes.guardar(u, "o que é fotossíntese?", "luz vira energia química")
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert '<option value="resposta">a resposta</option>' in html
    assert "significado</option>" not in html
