"""ADR 0105: a nota de um registro é sempre privada, mesmo com o registro público.

Outra pessoa e um visitante sem login veem o item, o status, as estrelas e o progresso,
mas nunca o texto da nota: no perfil, em Amigos (Feed) e na página do item. O dono continua
vendo a nota na Biblioteca e na edição.
"""

import pytest
from django.urls import reverse

from tracker import exportar_md, servicos
from tracker.models import Colecao, Entrada, Status, Visibilidade

NOTA = "monads ainda confusos, perguntar à Júlia"
NOTA_CONCLUIDO = "rever operadores focais da álgebra de mapas"


@pytest.fixture
def cenario(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    estudando, _ = servicos.adicionar(ana, titulo="Learn You a Haskell", tipo="livro",
                                      status=Status.ESTUDANDO,
                                      visibilidade=Visibilidade.PUBLICO)
    servicos.atualizar_registro(ana, estudando.id, notas=NOTA, avaliacao=4)
    concluido, _ = servicos.adicionar(ana, titulo="Cartographic Modeling", tipo="livro",
                                      status=Status.CONCLUIDO,
                                      visibilidade=Visibilidade.PUBLICO)
    servicos.atualizar_registro(ana, concluido.id, notas=NOTA_CONCLUIDO)
    servicos.seguir(bia, "ana")
    return ana, bia, estudando, concluido


def _paginas_publicas(estudando, concluido):
    return [
        reverse("perfil", args=["ana"]),
        reverse("item", args=[estudando.item_id]),
        reverse("item", args=[concluido.item_id]),
    ]


def _sem_notas(html: str, url: str):
    assert NOTA not in html, url
    assert NOTA_CONCLUIDO not in html, url
    # nem o começo, que o resumo de 280 caracteres mostraria
    assert "monads ainda" not in html, url


def test_visitante_sem_login_nao_ve_as_notas(client, cenario):
    _, _, estudando, concluido = cenario
    # O perfil pede login (ADR 0117); as páginas dos itens continuam abertas.
    assert client.get(reverse("perfil", args=["ana"])).status_code == 302
    for url in _paginas_publicas(estudando, concluido)[1:]:
        r = client.get(url)
        assert r.status_code == 200, url
        html = r.content.decode()
        assert "Learn You a Haskell" in html or "Cartographic Modeling" in html, url
        _sem_notas(html, url)


def test_outra_pessoa_nao_ve_as_notas(client, cenario):
    _, bia, estudando, concluido = cenario
    client.force_login(bia)
    for url in _paginas_publicas(estudando, concluido) + [reverse("feed")]:
        r = client.get(url)
        assert r.status_code == 200, url
        _sem_notas(r.content.decode(), url)


def test_amigos_mostra_o_item_publico_sem_a_nota(client, cenario):
    _, bia, _, _ = cenario
    client.force_login(bia)
    html = client.get(reverse("feed")).content.decode()
    assert "Learn You a Haskell" in html
    assert "status-estudando" in html
    _sem_notas(html, "feed")


def test_dono_ve_a_propria_nota_so_no_que_e_dele(client, cenario):
    ana, _, estudando, _ = cenario
    client.force_login(ana)
    assert NOTA in client.get(reverse("meus_itens")).content.decode()
    assert NOTA in client.get(reverse("editar_registro", args=[estudando.id])).content.decode()
    # No próprio perfil, a pessoa vê o que os outros veem.
    _sem_notas(client.get(reverse("perfil", args=["ana"])).content.decode(), "perfil")


def test_edicao_avisa_que_so_o_dono_ve_a_nota(client, cenario):
    ana, _, estudando, _ = cenario
    client.force_login(ana)
    html = client.get(reverse("editar_registro", args=[estudando.id])).content.decode()
    assert "Só você vê" in html


def test_colecao_publica_nao_leva_as_notas_do_registro(client, cenario):
    ana, bia, estudando, _ = cenario
    c = Colecao.objects.create(usuario=ana, nome="Funcional",
                               visibilidade=Visibilidade.PUBLICO)
    Entrada.objects.create(colecao=c, registro=estudando, nota="leia o cap. 3 primeiro")
    for leitor in (None, bia):
        if leitor:
            client.force_login(leitor)
        html = client.get(reverse("colecao", args=[c.id])).content.decode()
        assert "leia o cap. 3 primeiro" in html  # a nota no contexto continua pública
        _sem_notas(html, "colecao")
        _sem_notas(exportar_md.colecao_markdown(c, leitor), "colecao.md")
