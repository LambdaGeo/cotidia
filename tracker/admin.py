from django.contrib import admin

from . import catalogo
from .models import (
    Autor,
    Autoria,
    Colecao,
    Entrada,
    Item,
    MetaEstudo,
    MetaRecorte,
    Perfil,
    Registro,
    Seguir,
    Sessao,
    TokenPessoal,
    Topico,
    Veiculo,
)


class AutoriaInline(admin.TabularInline):
    model = Autoria
    extra = 0
    autocomplete_fields = ["autor"]


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["titulo", "tipo", "autores", "onde", "ano", "doi"]
    list_filter = ["tipo", "onde__categoria"]
    search_fields = ["titulo", "doi", "autorias__autor__sobrenome", "autorias__autor__nome"]
    autocomplete_fields = ["onde", "editora"]
    inlines = [AutoriaInline]


@admin.action(description="Mesclar os selecionados no mais usado")
def mesclar_autores(modeladmin, request, queryset):
    lista = sorted(queryset, key=lambda a: -a.autorias.count())
    movidas = catalogo.mesclar_autores(lista[0], lista[1:])
    modeladmin.message_user(request, f"{len(lista) - 1} mesclado(s) em “{lista[0]}”; "
                                      f"{movidas} autoria(s) movida(s).")


@admin.action(description="Mesclar os selecionados no mais usado")
def mesclar_veiculos(modeladmin, request, queryset):
    lista = sorted(queryset, key=lambda v: -(v.itens.count() + v.itens_editados.count()))
    movidos = catalogo.mesclar_veiculos(lista[0], lista[1:])
    modeladmin.message_user(request, f"{len(lista) - 1} mesclado(s) em “{lista[0]}”; "
                                      f"{movidos} referência(s) movida(s).")


@admin.register(Autor)
class AutorAdmin(admin.ModelAdmin):
    list_display = ["sobrenome", "nome", "orcid", "criado_em"]
    search_fields = ["sobrenome", "nome", "orcid"]
    actions = [mesclar_autores]


@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ["nome", "categoria", "site", "criado_em"]
    list_filter = ["categoria"]
    search_fields = ["nome"]
    actions = [mesclar_veiculos]


@admin.register(Registro)
class RegistroAdmin(admin.ModelAdmin):
    list_display = ["item", "usuario", "status", "avaliacao", "visibilidade", "atualizado_em"]
    list_filter = ["status", "visibilidade", "topicos"]
    search_fields = ["item__titulo", "usuario__username", "notas"]
    autocomplete_fields = ["item"]
    filter_horizontal = ["topicos"]


@admin.register(Topico)
class TopicoAdmin(admin.ModelAdmin):
    search_fields = ["nome"]


@admin.register(Seguir)
class SeguirAdmin(admin.ModelAdmin):
    list_display = ["seguidor", "seguido", "criado_em"]


@admin.register(TokenPessoal)
class TokenPessoalAdmin(admin.ModelAdmin):
    list_display = ["usuario", "nome", "revogado", "criado_em", "usado_em"]
    readonly_fields = ["token_hash"]


class EntradaInline(admin.TabularInline):
    model = Entrada
    extra = 0
    autocomplete_fields = ["registro"]


@admin.register(Colecao)
class ColecaoAdmin(admin.ModelAdmin):
    list_display = ["nome", "usuario", "tipo", "visibilidade", "atualizado_em"]
    list_filter = ["tipo", "visibilidade"]
    search_fields = ["nome", "descricao"]
    inlines = [EntradaInline]


@admin.register(Sessao)
class SessaoAdmin(admin.ModelAdmin):
    list_display = ["data", "usuario", "registro", "minutos", "nota"]
    list_filter = ["data"]
    date_hierarchy = "data"
    search_fields = ["registro__item__titulo", "nota"]


@admin.register(MetaEstudo)
class MetaEstudoAdmin(admin.ModelAdmin):
    list_display = ["usuario", "tipo", "valor"]


@admin.register(MetaRecorte)
class MetaRecorteAdmin(admin.ModelAdmin):
    list_display = ["usuario", "recorte", "tipo", "valor"]


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ["usuario", "visibilidade_padrao", "bio"]
