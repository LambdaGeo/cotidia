import pytest

from tracker import portabilidade, producoes, servicos
from tracker.models import Autor, Autoria, Item, Registro, Status, Visibilidade


def obra(usuario, titulo, autor, **dados):
    item = Item.objects.create(titulo=titulo, criado_por=usuario)
    Autoria.objects.create(item=item, autor=autor)
    return Registro.objects.create(usuario=usuario, item=item, **dados)


@pytest.mark.django_db
def test_sugestoes_privadas_confirmadas_sem_mudar_estado(client, logado, criar_usuario):
    ana = logado("ana")
    bob = criar_usuario("bob")
    autor = Autor.objects.create(nome="Sérgio Souza", sobrenome="Costa")
    outro = Autor.objects.create(nome="Sérgio", sobrenome="Costa")
    r = obra(ana, "Minha pesquisa", autor, status=Status.CONCLUIDO,
             visibilidade=Visibilidade.PRIVADO, notas="Rascunho")
    falso = obra(ana, "Outro Sérgio", outro)
    arquivado = obra(ana, "Arquivado", autor, arquivado=True)
    ja = obra(ana, "Em andamento", autor, producao=True, etapa_producao="publicada")
    secreto = obra(bob, "Segredo do Bob", autor)
    assert client.post("/producoes/autoria/", {"nome": " sergio souza costa "}).status_code == 302
    pagina = client.get("/producoes/").content.decode()
    assert "Minha pesquisa" in pagina
    assert "Segredo do Bob" not in pagina and "Outro Sérgio" not in pagina
    assert "Arquivado" not in pagina
    r.refresh_from_db()
    assert not r.producao
    assert client.post("/producoes/confirmar/", {
        "registro": [r.pk, falso.pk, arquivado.pk, ja.pk, secreto.pk],
    }).status_code == 302
    r.refresh_from_db()
    assert r.producao and r.etapa_producao == "indefinida"
    assert r.status == Status.CONCLUIDO and r.notas == "Rascunho"
    assert r.visibilidade == Visibilidade.PRIVADO
    assert servicos.perfil_de(ana).autor_id is None
    for reg in (falso, arquivado, secreto, ja):
        reg.refresh_from_db()
    assert not falso.producao and not arquivado.producao and not secreto.producao
    assert ja.etapa_producao == "publicada"


@pytest.mark.django_db
def test_nome_portatil_previa_e_preservacao(criar_usuario):
    origem = criar_usuario("origem")
    destino = criar_usuario("destino")
    producoes.definir_nome(origem, "Sérgio Costa")
    dados = portabilidade.exportar(origem)
    assert dados["_cotidia_offline"] == 1 and dados["_autor_local"] == "Sérgio Costa"
    assert "_autor_local" not in portabilidade.exportar(origem, [])
    resumo = portabilidade.importar(destino, dados, confirmar=False)
    assert resumo.autor_producao_importado and not resumo.vazio
    assert not servicos.perfil_de(destino).nome_autor_producao
    portabilidade.importar(destino, dados)
    assert servicos.perfil_de(destino).nome_autor_producao == "Sérgio Costa"
    producoes.definir_nome(destino, "Outro nome")
    portabilidade.importar(destino, dados)
    assert servicos.perfil_de(destino).nome_autor_producao == "Outro nome"
    assert servicos.perfil_de(destino).autor_id is None


@pytest.mark.django_db
def test_nome_opcional_e_selecao_revalidada(client, logado):
    usuario = logado("ana")
    autor = Autor.objects.create(nome="Ana", sobrenome="Silva")
    r = obra(usuario, "Artigo", autor)
    producoes.definir_nome(usuario, "Ana Silva")
    assert producoes.sugeridas(usuario, "Ana Silva").count() == 1
    assert client.post("/producoes/autoria/", {"nome": ""}).status_code == 302
    client.post("/producoes/confirmar/", {"registro": r.pk})
    r.refresh_from_db()
    assert not r.producao
    assert client.post("/producoes/autoria/", {"nome": "!!!"}).status_code == 302
    assert not servicos.perfil_de(usuario).nome_autor_producao
