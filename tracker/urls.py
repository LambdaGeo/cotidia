from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("entrar/", auth_views.LoginView.as_view(), name="entrar"),
    path("sair/", auth_views.LogoutView.as_view(), name="sair"),
    path("cadastro/", views.cadastro, name="cadastro"),
    path("meus/", views.meus_itens, name="meus_itens"),
    path("meus/adicionar/", views.adicionar, name="adicionar"),
    path("meus/<int:registro_id>/", views.editar_registro, name="editar_registro"),
    path("meus/<int:registro_id>/colecoes/", views.registro_para_colecao,
         name="registro_para_colecao"),
    path("meus/<int:registro_id>/remover/", views.remover_registro, name="remover_registro"),
    path("item/<int:item_id>/", views.detalhe_item, name="item"),
    path("feed/", views.feed, name="feed"),
    path("u/<str:username>/", views.perfil, name="perfil"),
    path("u/<str:username>/seguir/", views.seguir, name="seguir"),
    path("colecoes/", views.lista_colecoes, name="colecoes"),
    path("colecoes/<int:colecao_id>/", views.detalhe_colecao, name="colecao"),
    path("colecoes/<int:colecao_id>/editar/", views.editar_colecao, name="editar_colecao"),
    path("colecoes/<int:colecao_id>/excluir/", views.excluir_colecao, name="excluir_colecao"),
    path("colecoes/<int:colecao_id>/adicionar/", views.adicionar_a_colecao,
         name="adicionar_a_colecao"),
    path("colecoes/<int:colecao_id>/bibtex/", views.bibtex_colecao, name="bibtex"),
    path("entradas/<int:entrada_id>/", views.editar_entrada, name="editar_entrada"),
    path("entradas/<int:entrada_id>/mover/", views.mover_entrada, name="mover_entrada"),
    path("entradas/<int:entrada_id>/remover/", views.remover_entrada, name="remover_entrada"),
    path("meus/<int:registro_id>/sessoes/", views.lancar_sessao, name="lancar_sessao"),
    path("meus/<int:registro_id>/cronometro/", views.iniciar_cronometro,
         name="iniciar_cronometro"),
    path("cronometro/parar/", views.parar_cronometro, name="parar_cronometro"),
    path("sessoes/<int:sessao_id>/remover/", views.remover_sessao, name="remover_sessao"),
    path("progresso/", views.progresso, name="progresso"),
    path("tokens/", views.tokens, name="tokens"),
    path("tokens/<int:token_id>/revogar/", views.revogar_token, name="revogar_token"),
]
