from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Registro, Status, TipoItem, Visibilidade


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
