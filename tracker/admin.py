from django.contrib import admin

from .models import (
    Colecao,
    Entrada,
    Item,
    MetaEstudo,
    Perfil,
    Registro,
    Seguir,
    Sessao,
    TokenPessoal,
    Topico,
)


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["titulo", "tipo", "autores", "ano", "doi"]
    list_filter = ["tipo"]
    search_fields = ["titulo", "autores", "doi"]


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


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ["usuario", "visibilidade_padrao", "bio"]
