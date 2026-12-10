"""Papéis e acessos (ADR 0096): curadoria, moderação e o que cada um vê."""

import pytest
from django.contrib.auth.models import Group
from django.urls import reverse

from tracker import estudo, papeis, servicos
from tracker.models import Visibilidade

NOTA_SECRETA = "anotação só da ana"


@pytest.fixture
def item_privado(criar_usuario):
    """Item que só a Ana tem, em privado, com nota."""
    ana = criar_usuario("ana")
    r, _ = servicos.adicionar(ana, "https://x.org/aula", titulo="Aula secreta")
    servicos.atualizar_registro(ana, r.id, notas=NOTA_SECRETA)
    return ana, r


def _no_grupo(usuario, nome, equipe=False):
    usuario.groups.add(Group.objects.get(name=nome))
    if equipe:
        usuario.is_staff = True
        usuario.save()
    # has_perm guarda as permissões em cache no objeto: relê do banco.
    return type(usuario).objects.get(id=usuario.id)


def test_grupos_existem_depois_do_migrate(db):
    curadoria = Group.objects.get(name=papeis.CURADORIA)
    codigos = set(curadoria.permissions.values_list("codename", flat=True))
    assert {"change_item", "change_autor", "delete_veiculo"} <= codigos
    assert not any("registro" in c or "sessao" in c for c in codigos)
    moderacao = Group.objects.get(name=papeis.MODERACAO)
    assert list(moderacao.permissions.values_list("codename", flat=True)) == [
        "moderar_conteudo"]


def test_garantir_grupos_e_idempotente(db):
    papeis.garantir_grupos()
    papeis.garantir_grupos()
    assert Group.objects.filter(name__in=papeis.PERMISSOES).count() == 2


@pytest.mark.parametrize("rota", ["item", "sou_autor", "capa_item", "editar_item"])
def test_item_so_privado_de_outra_pessoa_e_404(client, item_privado, criar_usuario, rota):
    _, r = item_privado
    client.force_login(criar_usuario("bia"))
    assert client.get(reverse(rota, args=[r.item_id])).status_code == 404


def test_anonimo_nao_ve_item_so_privado(client, item_privado):
    _, r = item_privado
    assert client.get(reverse("item", args=[r.item_id])).status_code == 404


def test_quero_estudar_nao_registra_item_escondido(client, item_privado, criar_usuario):
    _, r = item_privado
    bia = criar_usuario("bia")
    client.force_login(bia)
    assert client.post(reverse("quero_estudar", args=[r.item_id])).status_code == 404
    assert not bia.registros.exists()


def test_dono_e_quem_tem_em_publico_mostram_o_item(client, item_privado, criar_usuario):
    ana, r = item_privado
    client.force_login(ana)
    assert client.get(reverse("item", args=[r.item_id])).status_code == 200
    servicos.atualizar_registro(ana, r.id, visibilidade=Visibilidade.PUBLICO)
    client.force_login(criar_usuario("bia"))
    assert client.get(reverse("item", args=[r.item_id])).status_code == 200


def test_curadoria_ve_e_corrige_qualquer_item(client, item_privado, criar_usuario):
    _, r = item_privado
    bia = criar_usuario("bia")
    assert not servicos.pode_editar_item(bia, r.item)
    bia = _no_grupo(bia, papeis.CURADORIA)
    assert servicos.pode_editar_item(bia, r.item)
    client.force_login(bia)
    assert client.get(reverse("item", args=[r.item_id])).status_code == 200
    resp = client.post(reverse("editar_item", args=[r.item_id]),
                       {"titulo": "Aula de RDF", "tipo": "video", "url": "https://x.org/aula"})
    assert resp.status_code == 302
    r.item.refresh_from_db()
    assert r.item.titulo == "Aula de RDF"


def test_curadoria_nao_ve_registros_no_admin(client, item_privado, criar_usuario):
    bia = _no_grupo(criar_usuario("bia"), papeis.CURADORIA, equipe=True)
    client.force_login(bia)
    assert client.get("/admin/tracker/item/").status_code == 200
    assert client.get("/admin/tracker/autor/").status_code == 200
    assert client.get("/admin/tracker/registro/").status_code == 403
    assert client.get("/admin/tracker/sessao/").status_code == 403


def test_moderacao_ainda_nao_edita_o_catalogo(criar_usuario, item_privado):
    _, r = item_privado
    caio = _no_grupo(criar_usuario("caio"), papeis.MODERACAO)
    assert papeis.e_moderador(caio) and not papeis.e_curador(caio)
    assert not servicos.pode_editar_item(caio, r.item)


def test_admin_nao_mostra_notas(client, item_privado, django_user_model):
    ana, r = item_privado
    estudo.registrar_sessao(ana, r.id, 30, nota="nota da sessão da ana")
    chefe = django_user_model.objects.create_superuser("chefe", password="x-senha-longa-1")
    client.force_login(chefe)
    pagina = client.get(f"/admin/tracker/registro/{r.id}/change/").content.decode()
    assert "Aula secreta" in pagina and NOTA_SECRETA not in pagina
    busca = client.get("/admin/tracker/registro/", {"q": "secreta"}).content.decode()
    assert NOTA_SECRETA not in busca
    sessoes = client.get("/admin/tracker/sessao/").content.decode()
    assert "nota da sessão da ana" not in sessoes
    sessao = r.sessoes.get()
    pagina = client.get(f"/admin/tracker/sessao/{sessao.id}/change/").content.decode()
    assert "nota da sessão da ana" not in pagina
