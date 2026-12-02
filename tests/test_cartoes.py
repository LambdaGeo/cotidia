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
    assert verso.startswith("quebrar<br>o gelo<br><br><i>He told a &lt;joke&gt;</i>")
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
    assert dados == [{"frente": "break the ice", "verso": "quebrar o gelo",
                      "exemplo": "He told a joke.", "origem": "Conversação com IA"}]
    assert "mostrar o significado primeiro" in html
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
    html = client.get(reverse("cartoes")).content.decode()
    assert "alternar-respostas" in html and "esperar ansiosamente" in html
    assert 'localStorage.getItem("at-respostas")' in html


def test_rodada_de_revisao_comeca_pelos_nunca_revisados(criar_usuario):
    u, outro = criar_usuario("ana"), criar_usuario("bia")
    criados = [cartoes.guardar(u, f"frase {i}", "x").cartao for i in range(25)]
    alheio = cartoes.guardar(outro, "alheio", "x").cartao
    primeira = cartoes.para_revisar(u)
    assert len(primeira) == cartoes.RODADA
    assert cartoes.marcar_revisados(u, [c.id for c in primeira] + [alheio.id, "x"]) == 20
    segunda = cartoes.para_revisar(u)
    assert {c.id for c in segunda[:5]} == {c.id for c in criados} - {c.id for c in primeira}
    assert segunda[5].id == primeira[0].id  # depois, os vistos há mais tempo
    alheio.refresh_from_db()
    assert alheio.revisado_em is None


def test_revisao_grava_e_oferece_mais_uma_rodada(client, logado):
    u = logado("ana")
    for i in range(30):
        cartoes.guardar(u, f"frase {i}", "x")
    html = client.get(reverse("revisar_cartoes")).content.decode()
    assert "Rodada de 20 de 30" in html and "Mais 20" in html
    c = Cartao.objects.filter(usuario=u).first()
    assert client.post(reverse("cartoes_revisados"), {"id": [c.id]}).json() == {"marcados": 1}
    assert client.get(reverse("cartoes_revisados")).status_code == 405


def test_lista_de_cartoes_mostra_50_e_depois_mais(client, logado):
    u = logado("ana")
    for i in range(60):
        cartoes.guardar(u, f"frase {i}", "x")
    html = client.get(reverse("cartoes")).content.decode()
    assert html.count('class="cartao cartao-aprendido') == 50
    assert "50 de 60" in html and "n=100" in html and "Revisar 20" in html
    html = client.get(reverse("cartoes") + "?n=100").content.decode()
    assert html.count('class="cartao cartao-aprendido') == 60 and "Mostrar mais" not in html
