"""Caderno privado e intercâmbio das anotações livres."""

import pytest
from django.urls import reverse

from tracker import anotacoes, colecoes, portabilidade, servicos
from tracker.models import Anotacao


def test_criar_sem_titulo_e_editar(client, logado):
    u = logado("ana")
    r = client.post(reverse("nova_anotacao"), {
        "titulo": "", "texto": "**Aprendi** algo.", "topicos_texto": "GIS, gis, Python",
        "fixada": "on",
    })
    nota = Anotacao.objects.get(usuario=u)
    assert r.status_code == 302 and nota.titulo == "" and nota.fixada
    assert list(nota.topicos.values_list("nome", flat=True)) == ["gis", "python"]
    url = reverse("editar_anotacao", args=[nota.pk])
    assert "<strong>Aprendi</strong>" in client.get(url).content.decode()
    client.post(url, {"titulo": "Ideia", "texto": "Novo texto", "topicos_texto": "python"})
    nota.refresh_from_db()
    assert nota.titulo == "Ideia" and not nota.fixada
    assert nota.texto == "Novo texto"
    assert str(nota.id_portatil)


def test_conteudo_e_vinculos(client, logado, criar_usuario):
    u = logado("ana")
    outra = criar_usuario("bia")
    reg, _ = servicos.adicionar(outra, "", titulo="Item alheio")
    col = colecoes.criar_colecao(outra, "Coleção alheia")
    url = reverse("nova_anotacao")
    assert client.post(url, {"titulo": "", "texto": ""}).status_code == 200
    assert client.post(url, {"texto": "Nota", "registro": reg.id}).status_code == 200
    assert client.post(url, {"texto": "Nota", "colecao": col.id}).status_code == 200
    assert not Anotacao.objects.filter(usuario=u).exists()
    assert client.get(url, {"item": reg.id}).status_code == 404


def test_privacidade_e_acoes(client, logado, criar_usuario):
    u = logado("ana")
    outra = criar_usuario("bia")
    nota = Anotacao.objects.create(usuario=outra, texto="segredo de Bia")
    propria = Anotacao.objects.create(usuario=u, texto="minha nota")
    assert "segredo de Bia" not in client.get(reverse("anotacoes")).content.decode()
    for nome in ("editar_anotacao", "remover_anotacao", "fixar_anotacao"):
        assert client.post(reverse(nome, args=[nota.pk])).status_code == 404
    assert client.get(reverse("novo_cartao"), {"anotacao": nota.pk}).status_code == 404
    assert client.get(reverse("fixar_anotacao", args=[propria.pk])).status_code == 405
    client.post(reverse("fixar_anotacao", args=[propria.pk]), {"fixada": "1"})
    propria.refresh_from_db()
    assert propria.fixada
    assert "minha nota" in client.get(
        reverse("novo_cartao"), {"anotacao": propria.pk}).content.decode()
    assert client.get(reverse("remover_anotacao", args=[propria.pk])).status_code == 200
    assert Anotacao.objects.filter(pk=propria.pk).exists()
    client.post(reverse("remover_anotacao", args=[propria.pk]))
    assert not Anotacao.objects.filter(pk=propria.pk).exists()


def test_busca_paginacao_e_vinculos(criar_usuario):
    u = criar_usuario("ana")
    r, _ = servicos.adicionar(u, "", titulo="Livro")
    c = colecoes.criar_colecao(u, "Trilha")
    n = Anotacao.objects.create(usuario=u, texto="busca GIS", registro=r, colecao=c, fixada=True)
    anotacoes.definir_topicos(n, ["GIS"])
    outra = Anotacao.objects.create(usuario=u, texto="outro")
    assert list(anotacoes.listar(u)) == [n, outra]
    assert list(anotacoes.listar(u, "GIS", "gis", r.id, c.id)) == [n]
    r.delete()
    c.delete()
    n.refresh_from_db()
    assert n.registro is None and n.colecao is None


def test_paginacao(client, logado):
    u = logado("ana")
    for i in range(33):
        Anotacao.objects.create(usuario=u, titulo=f"Nota {i:02}")
    assert len(client.get(reverse("anotacoes")).context["pagina"]) == 30
    assert len(client.get(reverse("anotacoes"), {"pagina": 2}).context["pagina"]) == 3


def test_json_portavel_e_sem_sobrescrever(criar_usuario):
    u, destino = criar_usuario("ana"), criar_usuario("bia")
    r, _ = servicos.adicionar(u, "", titulo="Livro")
    c = colecoes.criar_colecao(u, "Trilha")
    colecoes.adicionar_a_colecao(u, c.id, r.id)
    n = Anotacao.objects.create(usuario=u, texto="**Olá**", registro=r, colecao=c, fixada=True)
    anotacoes.definir_topicos(n, ["GIS"])
    Anotacao.objects.create(usuario=destino, texto="Não exportar")
    dados = portabilidade.ler(portabilidade.exportar_texto(u))
    assert dados["_cotidia_offline"] == 1
    assert len(dados["_anotacoes"]) == 1
    assert dados["_anotacoes"][0]["_id_local"] == str(n.id_portatil)
    previa = portabilidade.importar(destino, dados, confirmar=False)
    assert previa.anotacoes_novas == 1 and not previa.vazio
    assert destino.anotacoes.count() == 1
    assert portabilidade.importar(destino, dados).anotacoes_novas == 1
    copia = destino.anotacoes.get(id_portatil=n.id_portatil)
    assert copia.titulo == "" and copia.texto == n.texto and copia.fixada
    assert copia.registro.usuario == destino and copia.colecao.usuario == destino
    assert copia.criado_em == n.criado_em
    assert list(copia.topicos.values_list("nome", flat=True)) == ["gis"]
    copia.texto = "editada no destino"
    copia.save()
    assert portabilidade.importar(destino, dados).anotacoes_novas == 0
    copia.refresh_from_db()
    assert copia.texto == "editada no destino"


def test_json_so_anotacoes_e_validacao(criar_usuario):
    u = criar_usuario("ana")
    dados = {"formato": "academic-tracker", "versao": 1, "_cotidia_offline": 1,
             "_anotacoes": [{"_id_local": "uuid-abc", "titulo": "", "texto": "do Android",
                             "topicos": ["gis"], "fixada": True}]}
    assert portabilidade.importar(u, dados, confirmar=False).anotacoes_novas == 1
    assert not u.anotacoes.exists()
    portabilidade.importar(u, dados)
    assert u.anotacoes.get().texto == "do Android"
    dados["_anotacoes"].append({"_id_local": "outro", "texto": "x", "colecao": "ausente"})
    with pytest.raises(portabilidade.ArquivoInvalido):
        portabilidade.importar(u, dados)
    assert u.anotacoes.count() == 1
