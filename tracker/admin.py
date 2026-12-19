from django.conf import settings
from django.contrib import admin
from django.contrib.admin.utils import unquote
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.template.response import TemplateResponse
from django.urls import path

from . import catalogo, senha
from .models import (
    AceiteTermo,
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
    Topico,
    Veiculo,
)
from .recursos import ligado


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


# As notas são da pessoa, mesmo num registro público (ADR 0096): o admin não as mostra nem
# busca nelas. Vale também para a nota das sessões.
@admin.register(Registro)
class RegistroAdmin(admin.ModelAdmin):
    list_display = ["item", "usuario", "status", "avaliacao", "visibilidade", "atualizado_em"]
    list_filter = ["status", "visibilidade", "topicos"]
    search_fields = ["item__titulo", "usuario__username"]
    exclude = ["notas"]
    autocomplete_fields = ["item"]
    filter_horizontal = ["topicos"]


@admin.register(Topico)
class TopicoAdmin(admin.ModelAdmin):
    search_fields = ["nome"]


@admin.register(Seguir)
class SeguirAdmin(admin.ModelAdmin):
    list_display = ["seguidor", "seguido", "criado_em"]


class EntradaInline(admin.TabularInline):
    model = Entrada
    extra = 0
    autocomplete_fields = ["registro"]


@admin.register(Colecao)
class ColecaoAdmin(admin.ModelAdmin):
    list_display = ["nome", "usuario", "visibilidade", "atualizado_em"]
    list_filter = ["visibilidade"]
    search_fields = ["nome", "descricao"]
    inlines = [EntradaInline]


@admin.register(Sessao)
class SessaoAdmin(admin.ModelAdmin):
    list_display = ["data", "usuario", "registro", "minutos"]
    list_filter = ["data"]
    date_hierarchy = "data"
    search_fields = ["registro__item__titulo"]
    exclude = ["nota"]


@admin.register(AceiteTermo)
class AceiteTermoAdmin(admin.ModelAdmin):
    """Quem aceitou o termo, qual versão e quando (ADR 0120). Só leitura: o aceite é da pessoa."""

    list_display = ["usuario", "versao", "aceito_em"]
    list_filter = ["versao"]
    search_fields = ["usuario__username"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(MetaEstudo)
class MetaEstudoAdmin(admin.ModelAdmin):
    list_display = ["usuario", "tipo", "valor"]


@admin.register(MetaRecorte)
class MetaRecorteAdmin(admin.ModelAdmin):
    list_display = ["usuario", "recorte", "tipo", "valor"]


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ["usuario", "visibilidade_padrao", "bio"]


# --- Conta: link de redefinição de senha (ADR 0099) -------------------------------------

User = get_user_model()


class ContaAdmin(UserAdmin):
    """O admin de usuários do Django, com o botão "Gerar link para criar senha nova"."""

    change_form_template = "admin/auth/user/change_form_cotidia.html"

    def get_urls(self):
        return [
            path("<path:object_id>/link-senha/", self.admin_site.admin_view(self.link_senha),
                 name="auth_user_link_senha"),
            *super().get_urls(),
        ]

    def link_senha(self, request, object_id):
        # Só superusuário: o link entra na conta da pessoa, e o papel de curadoria ou
        # moderação não deve poder fazer isso (ADR 0096).
        if not request.user.is_superuser or not ligado("login"):
            raise PermissionDenied
        conta = self.get_object(request, unquote(object_id))
        if conta is None:
            raise Http404
        contexto = {
            **self.admin_site.each_context(request),
            "opts": self.opts,
            "conta": conta,
            "title": f"Link para criar senha nova: {conta.get_username()}",
            "horas": settings.PASSWORD_RESET_TIMEOUT // 3600,
        }
        if request.method == "POST" and conta.is_active:
            contexto["link"] = senha.link_para(request, conta)
            # Fica no histórico da conta quem gerou e quando; o link, não.
            self.log_change(request, conta, "Gerou link para criar senha nova.")
        return TemplateResponse(request, "admin/auth/user/link_senha.html", contexto)


admin.site.unregister(User)
admin.site.register(User, ContaAdmin)
