"""A migração 0035 (ADR 0059) transforma a situação dos projetos em seções."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

ANTES = [("tracker", "0034_rotulo_trilha")]
DEPOIS = [("tracker", "0035_colecao_sem_tipo")]


@pytest.fixture
def volta_ao_fim():
    """Deixa o banco na última migração: sem isso, a limpeza do PostgreSQL esbarra nas
    tabelas antigas (ex.: tokens, que a 0038 apaga) que ainda apontam para auth_user."""
    yield
    ex = MigrationExecutor(connection)
    ex.loader.build_graph()
    ex.migrate(ex.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_situacao_vira_secoes(volta_ao_fim):
    ex = MigrationExecutor(connection)
    ex.migrate(ANTES)
    apps = ex.loader.project_state(ANTES).apps
    Usuario = apps.get_model("auth", "User")
    Item = apps.get_model("tracker", "Item")
    Registro = apps.get_model("tracker", "Registro")
    Colecao = apps.get_model("tracker", "Colecao")
    Secao = apps.get_model("tracker", "Secao")
    Entrada = apps.get_model("tracker", "Entrada")
    u = Usuario.objects.create(username="ana")

    def reg(titulo):
        return Registro.objects.create(usuario=u, item=Item.objects.create(titulo=titulo,
                                                                         criado_por=u))

    proj = Colecao.objects.create(usuario=u, nome="Artigo", tipo="projeto")
    intro = Secao.objects.create(colecao=proj, nome="Introdução", ordem=0)
    Entrada.objects.create(colecao=proj, registro=reg("A"), situacao="em_uso")
    Entrada.objects.create(colecao=proj, registro=reg("B"), situacao="avaliando")
    Entrada.objects.create(colecao=proj, registro=reg("C"), situacao="descartada",
                           secao=intro, nota="velha")
    igual = Colecao.objects.create(usuario=u, nome="Tudo igual", tipo="projeto")
    Entrada.objects.create(colecao=igual, registro=reg("D"), situacao="avaliando")

    ex = MigrationExecutor(connection)
    ex.loader.build_graph()
    ex.migrate(DEPOIS)
    apps = ex.loader.project_state(DEPOIS).apps
    Entrada = apps.get_model("tracker", "Entrada")
    Secao = apps.get_model("tracker", "Secao")
    por_titulo = {e.registro.item.titulo: e for e in Entrada.objects.select_related(
        "secao", "registro__item")}
    assert por_titulo["A"].secao.nome == "Em uso"
    assert por_titulo["B"].secao.nome == "Em avaliação"
    assert por_titulo["C"].secao.nome == "Introdução"  # já tinha seção: mantém
    assert por_titulo["C"].nota == "Situação no projeto: Descartados.\n\nvelha"
    assert por_titulo["D"].secao is None  # projeto com uma situação só: nada muda
    assert list(Secao.objects.filter(colecao__nome="Artigo").order_by("ordem")
                .values_list("nome", flat=True)) == ["Introdução", "Em uso", "Em avaliação"]
