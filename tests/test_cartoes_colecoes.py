import datetime as dt

import pytest
from django.utils import timezone

from tracker import backup_portatil, cartoes, portabilidade
from tracker.models import Cartao, Colecao, MetaAnual, Visibilidade
from tracker.servicos import NaoEncontrado


@pytest.mark.django_db
def test_colecao_opcional_privada_e_revisao(client, logado, criar_usuario):
    ana = logado("ana")
    bob = criar_usuario("bob")
    c = Colecao.objects.create(usuario=ana, nome="Computação", visibilidade=Visibilidade.PUBLICO)
    alheia = Colecao.objects.create(usuario=bob, nome="Outra")
    r = client.post("/cartoes/", {"frente": "O que é recursão?", "colecao": c.pk})
    assert r.status_code == 302
    cartao = Cartao.objects.get(usuario=ana)
    assert cartao.colecao_id == c.pk and cartao.registro_id is None
    cartoes.guardar(ana, "Sem grupo")
    cartoes.guardar(bob, "Segredo", colecao_id=alheia.pk)
    with pytest.raises(NaoEncontrado):
        cartoes.guardar(ana, "Tentativa", colecao_id=alheia.pk)
    with pytest.raises(NaoEncontrado):
        cartoes.editar(ana, cartao.pk, frente=cartao.frente, colecao_id=alheia.pk)
    assert [x.pk for x in cartoes.listar(ana, colecao_id=c.pk)] == [cartao.pk]
    assert [x.pk for x in cartoes.para_revisar(ana, colecao_id=c.pk)] == [cartao.pk]
    assert cartoes.para_hoje(ana, colecao_id=c.pk).count() == 1
    grupos = cartoes.grupos(ana, "colecao")
    assert {g.rotulo for g in grupos} == {"Computação", "sem coleção"}
    pagina = client.get(f"/cartoes/?colecao={c.pk}")
    assert pagina.context["n_filtrados"] == 1
    assert [x.pk for x in pagina.context["cartoes"]] == [cartao.pk]
    revisao = client.get(f"/cartoes/revisar/?colecao={c.pk}")
    assert [x["id"] for x in revisao.context["cartoes_json"]] == [cartao.pk]
    assert not cartoes.listar(ana, colecao_id=alheia.pk).exists()
    cartoes.editar(ana, cartao.pk, frente=cartao.frente, verso="Uma função chama a si mesma")
    cartao.refresh_from_db()
    assert cartao.colecao_id == c.pk
    c.delete()
    cartao.refresh_from_db()
    assert cartao.colecao_id is None


@pytest.mark.django_db
def test_intercambio_zip_e_json_de_cartao_colecao_e_meta(criar_usuario):
    origem = criar_usuario("origem")
    destino = criar_usuario("destino")
    c = Colecao.objects.create(usuario=origem, nome="Estudos")
    cartao = cartoes.guardar(origem, "Questão", colecao_id=c.pk).cartao
    revisado = timezone.now() - dt.timedelta(days=1)
    Cartao.objects.filter(pk=cartao.pk).update(
        caixa=2, revisado_em=revisado, proxima_revisao=timezone.localdate())
    MetaAnual.objects.create(usuario=origem, ano=2027, tipo="livro", quantidade=12)
    dados = portabilidade.exportar(origem)
    assert dados["_cotidia_offline"] == 1
    assert dados["_metas_anuais"] == [{"ano": 2027, "tipo": "livro", "quantidade": 12}]
    assert dados["cartoes"][0]["_colecao"] == "Estudos"
    assert dados["cartoes"][0]["revisado_em"] == revisado.isoformat()
    parcial = portabilidade.exportar(origem, [c.pk])
    assert parcial["cartoes"][0]["_colecao"] == "Estudos"
    assert "_metas_anuais" not in parcial
    assert "revisado_em" not in parcial["cartoes"][0]
    zip_bytes = backup_portatil.exportar(origem)
    resumo = backup_portatil.importar(destino, zip_bytes, confirmar=False)
    assert resumo.cartoes_novos == 1 and resumo.metas_anuais_novas == 1
    assert not Cartao.objects.filter(usuario=destino).exists()
    assert not MetaAnual.objects.filter(usuario=destino).exists()
    backup_portatil.importar(destino, zip_bytes)
    novo = Cartao.objects.get(usuario=destino)
    assert novo.colecao.usuario_id == destino.pk and novo.colecao.nome == "Estudos"
    assert novo.revisado_em == revisado and novo.caixa == 2
    assert novo.proxima_revisao == timezone.localdate()
    meta = MetaAnual.objects.get(usuario=destino)
    assert meta.quantidade == 12
    meta.quantidade = 20
    meta.save()
    cartoes.editar(destino, novo.pk, frente=novo.frente, colecao_id=None)
    portabilidade.importar(destino, dados)
    novo.refresh_from_db()
    meta.refresh_from_db()
    assert novo.colecao_id is None and meta.quantidade == 20


@pytest.mark.django_db
def test_colecao_inexistente_rejeita_arquivo(criar_usuario):
    usuario = criar_usuario("ana")
    dados = portabilidade.exportar(usuario)
    dados["_cotidia_offline"] = 1
    dados["cartoes"] = [{"frente": "Questão", "_colecao": "Desconhecida"}]
    with pytest.raises(portabilidade.ArquivoInvalido):
        portabilidade.importar(usuario, dados)
    assert not Cartao.objects.filter(usuario=usuario).exists()
