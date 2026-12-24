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


def test_chave_produzindo_ligada_mostra_tudo(client, sergio):
    """Adendo à ADR 0114: "Produzindo" é um botão de ligar e desligar, ligado por padrão."""
    _novo(client, titulo="Tese em produção", producao="on")
    _novo(client, titulo="Leitura qualquer")
    client.get("/meus/?f=1")  # consome os avisos de "adicionado", que trazem os títulos
    pagina = client.get("/meus/?f=1").content.decode()
    assert "Tese em produção" in pagina and "Leitura qualquer" in pagina
    assert 'role="switch" aria-checked="true"' in pagina and "Produzindo oculto" not in pagina


def test_chave_produzindo_desligada_esconde_as_obras(client, sergio):
    _novo(client, titulo="Tese em produção", producao="on")
    _novo(client, titulo="Leitura qualquer")
    client.get("/meus/?f=1")
    filtrada = client.get("/meus/?f=1&produzindo=0").content.decode()
    assert "Leitura qualquer" in filtrada and "Tese em produção" not in filtrada
    assert 'role="switch" aria-checked="false"' in filtrada
    assert '<span class="ativo">Produzindo oculto</span>' in filtrada
    assert '<input type="hidden" name="produzindo" value="0">' in filtrada  # a busca mantém


def test_valor_antigo_ou_estranho_nao_filtra(client, sergio):
    """"produzindo=1" (só as obras, antes do adendo) pode estar lembrado: agora mostra tudo."""
    _novo(client, titulo="Tese em produção", producao="on")
    _novo(client, titulo="Leitura qualquer")
    for valor in ("1", "x"):
        html = client.get(f"/meus/?f=1&produzindo={valor}").content.decode()
        assert "Tese em produção" in html and "Leitura qualquer" in html


def test_desligada_soma_com_tipo_status_e_visibilidade(client, sergio, settings):
    settings.RECURSOS = {**settings.RECURSOS, "social": True}
    _novo(client, titulo="Livro meu", tipo="livro", producao="on")
    _novo(client, titulo="Livro lido", tipo="livro", visibilidade="publico")
    _novo(client, titulo="Livro privado", tipo="livro")
    _novo(client, titulo="Artigo lido", tipo="artigo", visibilidade="publico")
    _novo(client, titulo="Livro na fila", tipo="livro", status="quero_estudar",
          visibilidade="publico")
    client.get("/meus/?f=1")
    pagina = client.get("/meus/?f=1&produzindo=0&tipo=livro&status=estudando&vis=publico")
    html = pagina.content.decode()
    assert "Livro lido" in html
    for fora in ("Livro meu", "Livro privado", "Artigo lido", "Livro na fila"):
        assert fora not in html
    assert '<span class="ativo">Produzindo oculto · ' in html


def test_desligada_fica_lembrada(client, sergio):
    _novo(client, titulo="Tese em produção", producao="on")
    _novo(client, titulo="Leitura qualquer")
    client.get("/meus/?f=1&produzindo=0")
    volta = client.get("/meus/")
    assert volta.status_code == 302 and "produzindo=0" in volta["Location"]
    assert "Tese em produção" not in client.get(volta["Location"]).content.decode()


def test_servico_filtra_nos_dois_sentidos(client, sergio):
    _novo(client, titulo="Tese em produção", producao="on")
    _novo(client, titulo="Leitura qualquer")

    def titulos(**k):
        return {r.item.titulo for r in servicos.meus_registros(sergio, **k)}

    assert titulos() == {"Tese em produção", "Leitura qualquer"}
    assert titulos(produzindo=True) == {"Tese em produção"}
    assert titulos(produzindo=False) == {"Leitura qualquer"}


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


def test_doi_depois_de_produzido_em_editar_dados_do_item(client, sergio):
    """O artigo nasce sem DOI (em produção) e ganha um ao ser publicado (ADR 0125)."""
    _novo(client, titulo="Dez anos do Decreto", tipo="artigo", producao="on")
    r = Registro.objects.get(usuario=sergio, item__titulo="Dez anos do Decreto")
    url = f"/item/{r.item_id}/editar/"
    assert 'name="doi"' in client.get(url).content.decode()
    base = {"titulo": "Dez anos do Decreto", "tipo": "artigo", "autores": "Costa, Sérgio",
            "onde_categoria": "periodico"}
    resposta = client.post(url, {**base, "doi": "isso não é DOI"})
    assert "DOI inválido" in resposta.content.decode()
    client.post(url, {**base, "doi": "https://doi.org/10.66104/N1RRQZ66"})
    r.item.refresh_from_db()
    assert r.item.doi == "10.66104/n1rrqz66"
    assert r.item.url == "https://doi.org/10.66104/n1rrqz66"  # sem link, o DOI vira o link
    assert r.item.titulo == "Dez anos do Decreto" and r.producao  # o resto fica como estava
    # outro item com o mesmo DOI não pode: o catálogo não duplica a obra
    outro, _ = servicos.adicionar(sergio, "", titulo="Outra obra", tipo="artigo")
    resposta = client.post(f"/item/{outro.item_id}/editar/",
                           {**base, "titulo": "Outra obra", "doi": "10.66104/n1rrqz66"})
    assert "já existe outro item com esse DOI" in resposta.content.decode()
    # apagar o campo tira o DOI
    client.post(url, {**base, "doi": "", "url": r.item.url})
    r.item.refresh_from_db()
    assert r.item.doi is None


def test_doi_na_edicao_completa_so_os_campos_vazios(client, sergio, monkeypatch):
    """Pôr o DOI na edição traz do Crossref o que falta, sem mexer no que foi digitado."""
    from tracker import crossref

    doi = "10.66104/n1rrqz66"
    meta = crossref.Metadados(
        titulo="DEZ ANOS DO DECRETO 8.777/2016", ano=2026, tipo="artigo",
        autores=[("Suelen", "Sousa"), ("Sérgio Souza", "Costa")],
        url=f"https://doi.org/{doi}", onde="REMUNOM", onde_categoria="periodico",
        editora="Editora X", volume="13", numero="26", paginas="1-30")
    monkeypatch.setattr(crossref, "buscar_metadados", lambda d: meta if d == doi else None)
    _novo(client, titulo="Dez anos do Decreto", tipo="artigo", producao="on")
    r = Registro.objects.get(usuario=sergio, item__titulo="Dez anos do Decreto")
    url = f"/item/{r.item_id}/editar/"
    base = {"titulo": "Dez anos do Decreto", "tipo": "artigo", "onde_categoria": "periodico",
            "volume": "99"}  # o volume digitado fica
    resposta = client.post(url, {**base, "doi": doi}, follow=True)
    texto = resposta.content.decode()
    assert "Pelo DOI, completei" in texto and "periódico ou evento" in texto
    item = r.item
    item.refresh_from_db()
    assert (item.titulo, item.volume) == ("Dez anos do Decreto", "99")  # digitados ficam
    assert (item.ano, item.onde.nome, item.numero, item.paginas) == (2026, "REMUNOM", "26", "1-30")
    assert item.editora is None  # artigo: a editora do Crossref não vira "onde"
    assert [a.sobrenome for a in item.lista_autores] == ["Sousa", "Costa"]
    # salvar de novo, já completo, não busca de novo nem troca os autores
    monkeypatch.setattr(crossref, "buscar_metadados", lambda d: pytest.fail("buscou de novo"))
    client.post(url, {**base, "doi": doi, "ano": "2026", "onde": "REMUNOM",
                      "autores": "Sousa, Suelen"})
    item.refresh_from_db()
    assert [a.sobrenome for a in item.lista_autores] == ["Sousa"]


def test_doi_nao_achado_no_crossref_salva_e_avisa(client, sergio):
    _novo(client, titulo="Artigo sem registro", tipo="artigo")
    r = Registro.objects.get(usuario=sergio, item__titulo="Artigo sem registro")
    resposta = client.post(f"/item/{r.item_id}/editar/",
                           {"titulo": "Artigo sem registro", "tipo": "artigo",
                            "onde_categoria": "periodico", "doi": "10.9999/inexistente"},
                           follow=True)
    assert "Não achei esse DOI no Crossref" in resposta.content.decode()
    r.item.refresh_from_db()
    assert r.item.doi == "10.9999/inexistente"
