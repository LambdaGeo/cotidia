"""Trocar a própria senha e apagar a própria conta (ADR 0113).

Antes, só quem administra mudava uma senha (link da ADR 0099) ou apagava uma conta (pelo
/admin). Num servidor com outras pessoas, cada uma precisa fazer as duas coisas sozinha."""

from django import forms
from django.contrib import messages
from django.contrib.auth import logout, password_validation, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters

from .recursos import requer_recurso
from .rotulos import SemDoisPontos


class TrocarSenhaForm(SemDoisPontos, forms.Form):
    atual = forms.CharField(
        label="Senha atual", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "autofocus": True}),
    )
    nova = forms.CharField(
        label="Senha nova", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Pelo menos 8 caracteres. Evite senhas comuns ou parecidas com o usuário.",
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_atual(self):
        atual = self.cleaned_data["atual"]
        if not self.user.check_password(atual):
            raise forms.ValidationError("A senha atual não confere. Confira e tente de novo.")
        return atual

    def clean_nova(self):
        nova = self.cleaned_data["nova"]
        password_validation.validate_password(nova, self.user)
        return nova


class ApagarContaForm(SemDoisPontos, forms.Form):
    usuario = forms.CharField(
        label="Seu usuário", strip=True,
        widget=forms.TextInput(attrs={"autocomplete": "off", "autocapitalize": "none"}),
    )
    senha = forms.CharField(
        label="Sua senha", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_usuario(self):
        usuario = self.cleaned_data["usuario"].removeprefix("@")
        if usuario.lower() != self.user.get_username().lower():
            raise forms.ValidationError(
                f"Escreva o seu usuário, {self.user.get_username()}, para confirmar.")
        return usuario

    def clean_senha(self):
        senha = self.cleaned_data["senha"]
        if not self.user.check_password(senha):
            raise forms.ValidationError("A senha não confere. Confira e tente de novo.")
        return senha


@never_cache
@sensitive_post_parameters("atual", "nova")
@requer_recurso("login")
@login_required
def trocar_senha(request):
    form = TrocarSenhaForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        request.user.set_password(form.cleaned_data["nova"])
        request.user.save()
        # Continua dentro neste aparelho; as sessões dos outros aparelhos caem.
        update_session_auth_hash(request, request.user)
        messages.success(request, "Senha trocada. Nos outros aparelhos, entre de novo.")
        return redirect("conta")
    return render(request, "tracker/trocar_senha.html", {"form": form})


@never_cache
@sensitive_post_parameters("senha")
@requer_recurso("login")
@login_required
def apagar_conta(request):
    user = request.user
    if user.is_superuser:
        # Sem esta trava, o servidor podia ficar sem ninguém para administrá-lo.
        return render(request, "tracker/apagar_conta.html", {"administra": True})
    form = ApagarContaForm(user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        logout(request)
        user.delete()  # registros, sessões, cartões e coleções vão junto (CASCADE)
        messages.success(request, "Sua conta foi apagada, com tudo o que era seu.")
        return redirect("entrar")
    contagem = {
        "itens": user.registros.count(),
        "sessoes": user.sessoes.count(),
        "minutos": user.sessoes.aggregate(t=Sum("minutos"))["t"] or 0,
        "cartoes": user.cartoes.count(),
        "colecoes": user.colecoes.count(),
    }
    return render(request, "tracker/apagar_conta.html", {"form": form, **contagem})
