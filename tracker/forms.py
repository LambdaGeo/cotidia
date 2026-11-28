from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Colecao, Entrada, Item, MetaEstudo, Registro, Status, TipoItem, Visibilidade


class CadastroForm(UserCreationForm):
    first_name = forms.CharField(label="Nome", max_length=150)

    class Meta(UserCreationForm.Meta):
        fields = ["username", "first_name"]


class AdicionarForm(forms.Form):
    doi_ou_url = forms.CharField(
        label="DOI ou URL",
        max_length=1000,
        widget=forms.TextInput(
            attrs={"placeholder": "10.1234/abcd ou https://...", "autofocus": True}
        ),
    )
    titulo = forms.CharField(
        label="Título",
        max_length=500,
        required=False,
        help_text="Com DOI, vem do Crossref. Com URL, é obrigatório.",
    )
    tipo = forms.ChoiceField(
        label="Tipo", choices=[("", "detectar")] + TipoItem.choices, required=False
    )
    status = forms.ChoiceField(choices=Status.choices, initial=Status.QUERO_ESTUDAR)
    visibilidade = forms.ChoiceField(choices=Visibilidade.choices, initial=Visibilidade.PRIVADO)
    topicos = forms.CharField(
        label="Tópicos",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "separados por vírgula"}),
    )


class RegistroForm(forms.ModelForm):
    avaliacao = forms.TypedChoiceField(
        label="Avaliação",
        choices=[("", "sem nota")] + [(i, "★" * i if i else "0") for i in range(6)],
        coerce=int,
        empty_value=None,
        required=False,
    )
    topicos_texto = forms.CharField(
        label="Tópicos",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "separados por vírgula"}),
    )

    class Meta:
        model = Registro
        fields = ["status", "avaliacao", "visibilidade", "notas"]
        widgets = {"notas": forms.Textarea(attrs={"rows": 8})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["topicos_texto"].initial = ", ".join(
                t.nome for t in self.instance.topicos.all()
            )


class TokenForm(forms.Form):
    nome = forms.CharField(
        label="Nome do token",
        max_length=80,
        initial="claude",
        help_text="Para lembrar onde ele está em uso.",
    )


class ColecaoForm(forms.ModelForm):
    class Meta:
        model = Colecao
        fields = ["nome", "tipo", "visibilidade", "descricao"]
        widgets = {"descricao": forms.Textarea(attrs={"rows": 3})}
        help_texts = {
            "tipo": "Trilha: itens em ordem, com progresso. Projeto: referências de um "
            "trabalho, com nota de uso e exportação BibTeX.",
            "visibilidade": "Numa coleção pública, os outros só veem os itens que você "
            "registrou como públicos.",
        }


class EntradaForm(forms.ModelForm):
    class Meta:
        model = Entrada
        fields = ["secao", "situacao", "nota"]
        widgets = {"nota": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Só as seções desta coleção podem ser escolhidas.
        self.fields["secao"].queryset = self.instance.colecao.secoes.all()
        self.fields["secao"].empty_label = "sem seção"


class SessaoForm(forms.Form):
    minutos = forms.IntegerField(min_value=1, max_value=720,
                                 widget=forms.NumberInput(attrs={"placeholder": "min"}))
    data = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    nota = forms.CharField(
        required=False,
        max_length=500,
        widget=forms.TextInput(attrs={"placeholder": "o que estudou (opcional)"}),
    )


class MetaForm(forms.ModelForm):
    class Meta:
        model = MetaEstudo
        fields = ["valor", "tipo"]
        labels = {"valor": "Meta", "tipo": ""}


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ["titulo", "tipo", "autores", "ano", "url"]
        help_texts = {"autores": "Separados por vírgula."}


class ContaForm(forms.Form):
    nome = forms.CharField(max_length=300)
    bio = forms.CharField(
        max_length=300, required=False, widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Aparece no seu perfil público. Ex.: área de pesquisa, instituição.",
    )
    visibilidade_padrao = forms.ChoiceField(
        label="Visibilidade dos novos itens",
        choices=Visibilidade.choices,
        help_text="Vale para o que você adicionar daqui em diante. Itens já cadastrados "
        "não mudam; dá para ajustar item a item.",
    )
