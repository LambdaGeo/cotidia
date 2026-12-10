from django.urls import reverse

from tracker import servicos
from tracker.models import Item, Visibilidade


def test_tipo_escolhido_no_cadastro(client, logado):
    logado("ana")
    client.post(reverse("adicionar"), {"doi_ou_url": "https://github.com/x/y", "titulo": "Repo Y",
                                       "tipo": "repositorio", "status": "quero_estudar",
                                       "visibilidade": "privado"})
    assert Item.objects.get().tipo == "repositorio"


def test_quem_cadastrou_corrige_o_item(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://x.org/aula", titulo="Aula")
    url = reverse("editar_item", args=[r.item_id])
    resp = client.post(url, {"titulo": "Aula de RDF", "tipo": "video", "autores": "Fulano",
                             "ano": "2023", "url": "https://x.org/aula"})
    assert resp.status_code == 302
    r.item.refresh_from_db()
    assert (r.item.titulo, r.item.tipo, r.item.ano) == ("Aula de RDF", "video", 2023)


def test_outra_pessoa_nao_corrige(client, criar_usuario, logado):
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, "https://x.org/aula", titulo="Aula",
                              visibilidade=Visibilidade.PUBLICO)
    logado("bia")
    url = reverse("editar_item", args=[r.item_id])
    assert client.get(url).status_code == 403
    assert client.post(url, {"titulo": "x", "tipo": "outro", "url": ""}).status_code == 403
    r.item.refresh_from_db()
    assert r.item.titulo == "Aula"


def test_correcao_rejeita_url_javascript(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "https://x.org/aula", titulo="Aula")
    client.post(reverse("editar_item", args=[r.item_id]),
                {"titulo": "Aula", "tipo": "outro", "url": "javascript:alert(1)"})
    r.item.refresh_from_db()
    assert r.item.url == "https://x.org/aula"


def test_doi_nao_encontrado_explica(criar_usuario, monkeypatch):
    import pytest

    from tracker import crossref, servicos

    monkeypatch.setattr(crossref, "buscar_metadados", lambda doi: None)
    with pytest.raises(servicos.Invalido, match="Não encontrei o DOI 10.9999/x no Crossref"):
        servicos.adicionar(criar_usuario("ana"), "10.9999/x")


def test_formulario_de_adicionar_avisa_que_esta_buscando(client, logado):
    logado("ana")
    html = client.get("/meus/").content.decode()
    assert "data-buscando" in html and "Buscando título, autores e periódico" in html
