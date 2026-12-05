"""Exportação e importação em JSON (ADR 0018)."""

import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from tracker import colecoes, estudo, portabilidade, servicos
from tracker.models import Colecao, Item, Registro, Sessao, Visibilidade


@pytest.fixture
def dados_da_ana(criar_usuario):
    ana = criar_usuario("ana")
    criar_usuario("bia")
    servicos.seguir(ana, "bia")
    r1, _ = servicos.adicionar(ana, "", titulo="Map Algebra", tipo="livro",
                               autores=["Tomlin, C. Dana"], visibilidade="publico",
                               topicos=["gis"])
    servicos.atualizar_registro(ana, r1.id, status="estudando", avaliacao=5,
                                notas="**ótimo**", visibilidade="publico")
    r2, _ = servicos.adicionar(ana, "https://www.coursera.org/learn/rdf", titulo="RDF",
                               tipo="curso")
    c = colecoes.criar_colecao(ana, "Mestrado")
    s = colecoes.criar_secao(ana, c.id, "Fundamentos")
    e = colecoes.adicionar_a_colecao(ana, c.id, r1.id, "base teórica")
    colecoes.mudar_secao(ana, e.id, s.id)
    colecoes.adicionar_a_colecao(ana, c.id, r2.id)
    estudo.registrar_sessao(ana, r1.id, 50)
    return ana, portabilidade.exportar(ana)


def test_exportacao_nao_tem_segredos_nem_dados_de_outros(dados_da_ana, criar_usuario):
    ana, dados = dados_da_ana
    servicos.criar_token(ana, "claude")
    texto = json.dumps(dados)
    assert dados["formato"] == "academic-tracker" and dados["versao"] == 1
    assert "at_" not in texto and "password" not in texto and "pbkdf2" not in texto
    assert dados["seguindo"] == ["bia"]
    assert len(dados["itens"]) == 2 and dados["itens"][0]["autores"][0]["sobrenome"] == "Tomlin"
    assert dados["itens"][1]["onde"] == {"nome": "Coursera", "categoria": "plataforma"}
    assert dados["colecoes"][0]["entradas"][0]["secao"] == "Fundamentos"


def test_importa_em_outra_conta_tudo_privado(dados_da_ana, criar_usuario):
    _, dados = dados_da_ana
    caio = criar_usuario("caio")
    resumo = portabilidade.importar(caio, dados)
    assert (resumo.registros_novos, resumo.colecoes_novas, resumo.sessoes_novas) == (2, 1, 1)
    # O curso (pela URL) é reaproveitado. O livro só tem título: só casa com itens
    # da própria pessoa, para não grudar em um homônimo de outra.
    assert resumo.itens_novos == 1
    r = Registro.objects.get(usuario=caio, item__titulo="Map Algebra")
    assert (r.status, r.avaliacao, r.notas) == ("estudando", 5, "**ótimo**")
    assert [t.nome for t in r.topicos.all()] == ["gis"]
    assert r.visibilidade == Visibilidade.PRIVADO
    assert Colecao.objects.get(usuario=caio).visibilidade == Visibilidade.PRIVADO
    entrada = Colecao.objects.get(usuario=caio).entradas.get(registro=r)
    assert (entrada.secao.nome, entrada.nota) == ("Fundamentos", "base teórica")


def test_manter_visibilidade_e_nao_subir_no_feed(dados_da_ana, criar_usuario):
    ana, dados = dados_da_ana
    caio, dani = criar_usuario("caio"), criar_usuario("dani")
    servicos.seguir(dani, "caio")
    antigo, _ = servicos.adicionar(caio, "", titulo="Recente", visibilidade="publico")
    for r in dados["registros"]:
        r["criado_em"] = r["atualizado_em"] = "2024-01-10T12:00:00+00:00"
    portabilidade.importar(caio, dados, manter_visibilidade=True)
    assert Registro.objects.get(usuario=caio, item__titulo="Map Algebra").publico
    feed = list(servicos.feed(dani))
    assert feed[0].item.titulo == "Recente"  # o importado não aparece como novo


def test_importar_duas_vezes_nao_duplica(dados_da_ana):
    ana, dados = dados_da_ana
    resumo = portabilidade.importar(ana, dados)
    assert resumo.vazio and resumo.registros_existentes == 2
    assert Registro.objects.filter(usuario=ana).count() == 2
    assert Sessao.objects.filter(usuario=ana).count() == 1
    assert Colecao.objects.get(usuario=ana).entradas.count() == 2


def test_nao_sobrescreve_o_que_ja_existe(dados_da_ana):
    ana, dados = dados_da_ana
    r = Registro.objects.get(usuario=ana, item__titulo="Map Algebra")
    servicos.atualizar_registro(ana, r.id, status="concluido", notas="mudei",
                                visibilidade="privado")
    portabilidade.importar(ana, dados, manter_visibilidade=True)
    r.refresh_from_db()
    assert (r.status, r.notas, r.visibilidade) == ("concluido", "mudei", "privado")


def test_restaura_em_instalacao_vazia(dados_da_ana):
    ana, dados = dados_da_ana
    Item.objects.all().delete()
    assert not Registro.objects.exists()
    resumo = portabilidade.importar(ana, dados)
    assert resumo.itens_novos == 2
    item = Item.objects.get(titulo="Map Algebra")
    assert item.autores == "C. Dana Tomlin" and item.criado_por == ana


def test_previa_nao_grava(dados_da_ana, criar_usuario):
    _, dados = dados_da_ana
    caio = criar_usuario("caio")
    resumo = portabilidade.importar(caio, dados, confirmar=False)
    assert resumo.registros_novos == 2
    assert not Registro.objects.filter(usuario=caio).exists()


@pytest.mark.parametrize("estrago,erro", [
    (lambda d: d.update(formato="outro"), "não é uma exportação"),
    (lambda d: d.update(versao=99), "versão"),
    (lambda d: d["itens"][0].update(url="javascript:alert(1)"), "http"),
    (lambda d: d["registros"][0].update(status="hackeado"), "status"),
    (lambda d: d["registros"][0].update(avaliacao=9), "avaliacao"),
    (lambda d: d["registros"][0].update(item="i999"), "inexistente"),
    (lambda d: d["sessoes"][0].update(minutos=-5), "minutos"),
])
def test_arquivo_invalido_nao_grava_nada(dados_da_ana, criar_usuario, estrago, erro):
    _, dados = dados_da_ana
    caio = criar_usuario("caio")
    estrago(dados)
    with pytest.raises(portabilidade.ArquivoInvalido, match=erro):
        portabilidade.importar(caio, portabilidade.ler(json.dumps(dados)))
    assert not Registro.objects.filter(usuario=caio).exists()  # tudo ou nada


def test_nao_json():
    with pytest.raises(portabilidade.ArquivoInvalido):
        portabilidade.ler("isto não é json")


def test_fluxo_web(client, dados_da_ana, criar_usuario):
    ana, _ = dados_da_ana
    client.force_login(ana)
    resposta = client.get(reverse("exportar") + "?escopo=tudo&formato=json")
    assert 'filename="cotidia-ana' in resposta["Content-Disposition"]
    conteudo = resposta.content
    caio = criar_usuario("caio")
    client.force_login(caio)
    arquivo = SimpleUploadedFile("backup.json", conteudo, content_type="application/json")
    previa = client.post(reverse("importar"), {"arquivo": arquivo})
    assert "Prévia" in previa.content.decode() and not Registro.objects.filter(usuario=caio)
    client.post(reverse("confirmar_importacao"))
    assert Registro.objects.filter(usuario=caio).count() == 2
    # sem arquivo pendente, confirmar não faz nada
    assert client.post(reverse("confirmar_importacao")).status_code == 302


def test_exportar_exige_login(client, db):
    assert client.get(reverse("exportar")).status_code == 302


def test_exportar_so_colecoes_escolhidas(dados_da_ana, criar_usuario):
    ana, _ = dados_da_ana
    solto, _ = servicos.adicionar(ana, "", titulo="Fora de coleção")
    outra = colecoes.criar_colecao(ana, "Outra")
    colecoes.adicionar_a_colecao(ana, outra.id, solto.id)
    mestrado = Colecao.objects.get(usuario=ana, nome="Mestrado")
    dados = portabilidade.exportar(ana, [mestrado.id])
    assert [c["nome"] for c in dados["colecoes"]] == ["Mestrado"]
    assert {i["titulo"] for i in dados["itens"]} == {"Map Algebra", "RDF"}
    assert len(dados["sessoes"]) == 1
    assert dados["perfil"] is None and dados["meta"] is None and dados["seguindo"] == []
    caio = criar_usuario("caio")
    assert portabilidade.importar(caio, dados).colecoes_novas == 1  # o arquivo parcial importa


def test_pagina_de_exportacao(client, dados_da_ana):
    ana, _ = dados_da_ana
    client.force_login(ana)
    assert "Mestrado" in client.get(reverse("exportar")).content.decode()
    r = client.get(reverse("exportar") + "?escopo=colecoes&formato=md")
    assert r.status_code == 302  # nenhuma coleção marcada


def test_nao_exporta_colecao_de_outra_pessoa(client, dados_da_ana, criar_usuario):
    ana, _ = dados_da_ana
    caio = criar_usuario("caio")
    alheia = colecoes.criar_colecao(caio, "Segredo do Caio")
    client.force_login(ana)
    r = client.get(reverse("exportar") + f"?escopo=colecoes&formato=json&colecao={alheia.id}")
    assert r.status_code == 302


def test_importar_abandonado_vira_pausado_e_arquivado(logado):
    from tracker import portabilidade
    from tracker.models import Registro

    ana = logado("ana")
    dados = {"formato": "academic-tracker", "versao": 1,
             "itens": [{"ref": "i1", "titulo": "Livro largado", "tipo": "livro"}],
             "registros": [{"item": "i1", "status": "abandonado"}]}
    portabilidade.importar(ana, dados)
    r = Registro.objects.get(usuario=ana)
    assert (r.status, r.arquivado) == ("pausado", True)


def test_arquivo_antigo_com_tipo_e_situacao(dados_da_ana, criar_usuario):
    _, dados = dados_da_ana
    c = dados["colecoes"][0]
    c["tipo"] = "projeto"  # campo de antes da ADR 0059: ignorado
    c["entradas"][0]["situacao"] = "em_uso"
    cris = criar_usuario("cris")
    portabilidade.importar(cris, dados)
    nova = Colecao.objects.get(usuario=cris, nome=c["nome"])
    assert any(e.nota.startswith("Situação no projeto: Em uso.") for e in nova.entradas.all())
