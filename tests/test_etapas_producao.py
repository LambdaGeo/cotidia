import pytest

from tracker import portabilidade, servicos
from tracker.models import EtapaProducao, Item, Registro, Status


@pytest.mark.django_db
def test_etapa_pessoal_e_portabilidade(client, logado, criar_usuario):
    ana = logado("ana")
    bob = criar_usuario("bob")
    obra = Item.objects.create(titulo="Artigo em elaboração", doi="10.1234/cotidia-teste")
    r = Registro.objects.create(usuario=ana, item=obra, producao=True, status=Status.ESTUDANDO)
    Registro.objects.create(usuario=bob, item=obra, producao=True,
                            etapa_producao=EtapaProducao.PUBLICADA)
    assert r.etapa_producao == EtapaProducao.INDEFINIDA
    resposta = client.post(f"/producoes/{r.id}/etapa/", {"etapa": "pausada"})
    assert resposta.status_code == 302
    r.refresh_from_db()
    assert r.etapa_producao == EtapaProducao.PAUSADA
    assert r.status == Status.ESTUDANDO
    assert b"Artigo em" in client.get("/producoes/?etapa=pausada").content
    assert b"Artigo em" not in client.get("/producoes/?etapa=publicada").content
    assert client.post(f"/producoes/{r.id}/etapa/", {"etapa": "invalida"}).status_code == 302
    r.refresh_from_db()
    assert r.etapa_producao == EtapaProducao.PAUSADA
    dados = portabilidade.exportar(ana)
    assert dados["_cotidia_offline"] == 1
    assert dados["registros"][0]["producao"] is True
    assert dados["registros"][0]["_etapa_producao"] == "pausada"
    destino = criar_usuario("destino")
    portabilidade.importar(destino, dados)
    novo = Registro.objects.get(usuario=destino)
    assert novo.producao and novo.etapa_producao == EtapaProducao.PAUSADA
    assert novo.status == Status.ESTUDANDO
    portabilidade.importar(bob, dados)
    assert Registro.objects.get(usuario=bob, item=obra).etapa_producao == "publicada"


@pytest.mark.django_db
def test_etapa_nao_autorizada_e_desmarcacao(client, logado, criar_usuario):
    ana = logado("ana")
    bob = criar_usuario("bob")
    obra = Item.objects.create(titulo="Obra")
    r = Registro.objects.create(usuario=bob, item=obra, producao=True)
    assert client.post(f"/producoes/{r.id}/etapa/", {"etapa": "publicada"}).status_code == 404
    meu = Registro.objects.create(usuario=ana, item=obra, producao=True, etapa_producao="publicada")
    servicos.atualizar_registro(ana, meu.id, producao=False)
    meu.refresh_from_db()
    assert meu.etapa_producao == "indefinida" and not meu.producao
    assert client.post(f"/producoes/{meu.id}/etapa/", {"etapa": "publicada"}).status_code == 302
    meu.refresh_from_db()
    assert meu.etapa_producao == "indefinida"
