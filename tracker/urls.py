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
    path("meus/<int:registro_id>/remover/", views.remover_registro, name="remover_registro"),
    path("item/<int:item_id>/", views.detalhe_item, name="item"),
    path("feed/", views.feed, name="feed"),
    path("u/<str:username>/", views.perfil, name="perfil"),
    path("u/<str:username>/seguir/", views.seguir, name="seguir"),
    path("tokens/", views.tokens, name="tokens"),
    path("tokens/<int:token_id>/revogar/", views.revogar_token, name="revogar_token"),
]
