"""Marca "Produzindo" (ADR 0114): diferencia a obra que a pessoa está produzindo, sem mudar
status, tempo, metas nem publicações."""
import pytest

from tracker import publicacoes, servicos
from tracker.models import Registro, Status


def _novo(client, **dados):
    base = {"doi_ou_url": "", "titulo": "", "tipo": "outro", "autores": "",
            "status": "estudando", "visibilidade": "privado", "topicos": ""}
    base.update(dados)
    return client.post("/meus/adicionar/", base)


def _detalhes(registro, **mudar):
    """O envio do salvamento automático da página do item, com Detalhes junto."""
    dados = {"status": registro.status, "avaliacao": "", "visibilidade": registro.visibilidade,
             "notas": registro.notas, "iniciado_em": "", "concluido_em": "",
             "producao_no_envio": "1"}
    if registro.producao:
        dados["producao"] = "on"
    dados.update(mudar)
    return {k: v for k, v in dados.items() if v is not None}


@pytest.fixture
def sergio(logado):
    return logado("sergio")


def test_estou_produzindo_no_novo_marca_o_registro_em_qualquer_tipo(client, sergio):
    _novo(client, titulo="Replicação do lulcc", tipo="pratica", producao="on")
    r = Registro.objects.get(usuario=sergio, item__titulo="Replicação do lulcc")
    assert r.producao and r.status == Status.ESTUDANDO
    assert r.selo_producao == "Produzindo"
    assert publicacoes.meu_autor(sergio) is None  # não vira publicação



def test_estou_produzindo_em_todos_os_atalhos(client, sergio):
    """A caixa está nos atalhos Livro, E-book, Prática e Artigo, além do "Outro item…"."""
    html = client.get("/meus/").content.decode()
    for atalho in ("livro", "ebook", "pratica", "artigo"):
        inicio = html.index(f'id="novo-{atalho}"')
        bloco = html[inicio:html.index("</form>", inicio)]
        assert 'name="producao"' in bloco, atalho
    # o atalho Artigo, sem DOI, marca o artigo em escrita
    _novo(client, titulo="Benchmark das extensões", tipo="artigo", status="quero_estudar",
          producao="on")
    r = Registro.objects.get(usuario=sergio, item__titulo="Benchmark das extensões")
    assert r.producao and r.item.tipo == "artigo" and r.status == Status.QUERO_ESTUDAR

def test_sem_a_caixa_nada_muda(client, sergio):
    _novo(client, titulo="Um livro para ler")
    assert not Registro.objects.get(item__titulo="Um livro para ler").producao


def test_eu_escrevi_ganha_da_caixa(client, sergio):
    _novo(client, titulo="Obra pronta", status=["estudando", "escrevi"], producao="on")
    assert not Registro.objects.filter(item__titulo="Obra pronta").exists()


def test_marcar_e_desmarcar_em_detalhes(client, sergio):
    _novo(client, titulo="Open LUCC workflow")
    r = Registro.objects.get(item__titulo="Open LUCC workflow")
    url = f"/meus/{r.id}/"
    client.post(url, _detalhes(r, producao="on"), HTTP_X_SALVAMENTO="automatico")
    r.refresh_from_db()
    assert r.producao
    client.post(url, _detalhes(r, producao=None), HTTP_X_SALVAMENTO="automatico")
    r.refresh_from_db()
    assert not r.producao


def test_envio_sem_detalhes_nao_desmarca(client, sergio):
    _novo(client, titulo="Artigo em produção", producao="on")
    r = Registro.objects.get(item__titulo="Artigo em produção")
    dados = _detalhes(r, producao=None, producao_no_envio=None)
    client.post(f"/meus/{r.id}/", dados, HTTP_X_SALVAMENTO="automatico")
    r.refresh_from_db()
    assert r.producao


def test_concluida_vira_produzido_e_continua_marcada(client, sergio):
    _novo(client, titulo="Curso de Haskell", producao="on")
    r = Registro.objects.get(item__titulo="Curso de Haskell")
    servicos.atualizar_registro(sergio, r.id, status=Status.CONCLUIDO)
    r.refresh_from_db()
    assert r.producao and r.selo_producao == "Produzido"
    assert publicacoes.meu_autor(sergio) is None


def test_filtro_produzindo(client, sergio):
    _novo(client, titulo="Tese em produção", producao="on")
    _novo(client, titulo="Leitura qualquer")
    pagina = client.get("/meus/?f=1").content.decode()
    assert "Produzindo" in pagina and "Leitura qualquer" in pagina
    filtrada = client.get("/meus/?f=1&produzindo=1").content.decode()
    assert "Tese em produção" in filtrada and "Leitura qualquer" not in filtrada


def test_filtro_some_para_quem_nao_tem_obra(client, sergio):
    _novo(client, titulo="Leitura qualquer")
    pagina = client.get("/meus/?f=1").content.decode()
    assert "Produção</p>" not in pagina and "faixa-producao" not in pagina


@pytest.mark.parametrize("visao", ["cards", "tabela", "kanban", "estante"])
def test_selo_em_todas_as_visoes(client, sergio, visao):
    _novo(client, titulo="Podcast em produção", tipo="podcast", producao="on")
    pagina = client.get(f"/meus/?f=1&visao={visao}").content.decode()
    assert 'class="selo-producao' in pagina


def test_selo_na_pagina_do_item(client, sergio):
    _novo(client, titulo="Livro em produção", tipo="livro", producao="on")
    r = Registro.objects.get(item__titulo="Livro em produção")
    pagina = client.get(f"/meus/{r.id}/").content.decode()
    assert 'class="selo-item"' in pagina and "checked> Estou produzindo" in pagina


def test_outra_pessoa_nao_ve_a_marca(client, sergio, criar_usuario, settings):
    settings.RECURSOS = {**settings.RECURSOS, "social": True}
    _novo(client, titulo="Obra pública", producao="on", visibilidade="publico")
    r = Registro.objects.get(item__titulo="Obra pública")
    client.force_login(criar_usuario("ana"))
    pagina = client.get(f"/item/{r.item.id}/").content.decode()
    assert "selo-producao" not in pagina
