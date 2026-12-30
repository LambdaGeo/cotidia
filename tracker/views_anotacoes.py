"""Anotações livres privadas, independentes do Diário e dos Cartões."""

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from . import anotacoes, cartoes
from .models import Anotacao, Colecao, Registro, Topico
from .rotulos import SemDoisPontos


class RegistroChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.item.titulo


class AnotacaoForm(SemDoisPontos, forms.ModelForm):
    registro = RegistroChoice(queryset=Registro.objects.none(), required=False,
                               label="Item", empty_label="Sem item")
    colecao = forms.ModelChoiceField(queryset=Colecao.objects.none(), required=False,
                                      label="Coleção", empty_label="Sem coleção")
    texto = forms.CharField(required=False, strip=False, max_length=50_000,
                            widget=forms.Textarea(attrs={
                                "rows": 12, "placeholder": "Escreva aqui…"}))
    topicos_texto = forms.CharField(label="Tópicos", required=False, max_length=3000)

    class Meta:
        model = Anotacao
        fields = ["titulo", "texto", "registro", "colecao", "fixada"]

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["registro"].queryset = usuario.registros.select_related("item").order_by(
            "item__titulo")
        self.fields["colecao"].queryset = usuario.colecoes.order_by("nome")
        if self.instance.pk:
            self.initial["topicos_texto"] = ", ".join(
                self.instance.topicos.values_list("nome", flat=True))

    def clean_topicos_texto(self):
        nomes = anotacoes.nomes_topicos(self.cleaned_data["topicos_texto"].split(","))
        if len(nomes) > 30 or any(len(n) > 80 for n in nomes):
            raise forms.ValidationError("Use até 30 tópicos, com até 80 caracteres cada.")
        return nomes

    def clean(self):
        dados = super().clean()
        if not (dados.get("titulo") or (dados.get("texto") or "").strip()):
            raise forms.ValidationError("Escreva um título ou o texto da anotação.")
        return dados


def _nota(request, pk):
    return get_object_or_404(Anotacao, usuario=request.user, pk=pk)


def _vinculo(request, chave, qs):
    valor = request.GET.get(chave, "")
    if not valor:
        return None
    if not valor.isascii() or not valor.isdigit() or len(valor) > 18:
        from django.http import Http404

        raise Http404
    return get_object_or_404(qs, pk=int(valor))


@login_required
@never_cache
@require_http_methods(["GET"])
def lista(request):
    registro = _vinculo(request, "item", request.user.registros.all())
    colecao = _vinculo(request, "colecao", request.user.colecoes.all())
    texto = request.GET.get("q", "").strip()[:200]
    topico = request.GET.get("topico", "").strip()[:80]
    qs = anotacoes.listar(request.user, texto, topico,
                         registro.pk if registro else None, colecao.pk if colecao else None)
    pagina = Paginator(qs, 30).get_page(request.GET.get("pagina"))
    filtros = request.GET.copy()
    filtros.pop("pagina", None)
    return render(request, "tracker/anotacoes.html", {
        "pagina": pagina, "texto": texto, "topico": topico, "filtros": filtros.urlencode(),
        "registro": registro, "colecao": colecao,
        "topicos": Topico.objects.filter(anotacoes__usuario=request.user).distinct(),
        "para_hoje": cartoes.para_hoje(request.user).count(), "aba": "anotacoes",
    })


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def editar(request, pk=None):
    nota = _nota(request, pk) if pk is not None else Anotacao(usuario=request.user)
    inicial = {}
    if pk is None and request.method == "GET":
        inicial = {"registro": _vinculo(request, "item", request.user.registros.all()),
                   "colecao": _vinculo(request, "colecao", request.user.colecoes.all())}
    form = AnotacaoForm(request.POST if request.method == "POST" else None,
                        usuario=request.user, instance=nota, initial=inicial)
    if request.method == "POST" and form.is_valid():
        nota = anotacoes.salvar(form, request.user)
        messages.success(request, "Anotação guardada.")
        return redirect("editar_anotacao", pk=nota.pk)
    return render(request, "tracker/editar_anotacao.html", {"form": form, "nota": nota})


@login_required
@never_cache
@require_POST
def fixar(request, pk):
    nota = _nota(request, pk)
    nota.fixada = request.POST.get("fixada") == "1"
    nota.save(update_fields=["fixada"])
    return redirect("anotacoes")


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def remover(request, pk):
    nota = _nota(request, pk)
    if request.method == "POST":
        nota.delete()
        messages.success(request, "Anotação removida.")
        return redirect("anotacoes")
    return render(request, "tracker/remover_anotacao.html", {"nota": nota})
