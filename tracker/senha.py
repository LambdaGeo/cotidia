"""Link de redefinição de senha gerado pelo administrador (ADR 0099).

Não há envio de e-mail: quem administra gera o link no /admin, na conta da pessoa, e manda
pelo canal da turma. O código do link é o token do Django (PasswordResetTokenGenerator):
deixa de valer quando a senha muda (vale uma vez só) e depois de PASSWORD_RESET_TIMEOUT.

O código vai depois do "#" do endereço (/senha/nova/#<uid>.<token>). O navegador não manda
essa parte ao servidor: o código não aparece no registro de acessos do uvicorn, do proxy
ou do Tailscale, nem no Referer. A página lê o "#", tira-o da barra de endereço e manda o
código num POST; daí em diante ele fica na sessão, como no fluxo do próprio Django."""

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model, login, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters

from . import termo
from .login import lembrar_aparelho, liberar_conta
from .recursos import requer_recurso
from .rotulos import SemDoisPontos

SESSAO = "_link_senha"


class SenhaNovaForm(SemDoisPontos, forms.Form):
    """Um campo só, com o olho de mostrar a senha, como no cadastro (ADR 0080)."""

    senha = forms.CharField(
        label="Senha nova", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "autofocus": True}),
        help_text="Pelo menos 8 caracteres. Evite senhas comuns ou parecidas com o usuário.",
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_senha(self):
        senha = self.cleaned_data["senha"]
        password_validation.validate_password(senha, self.user)
        return senha

    def save(self):
        self.user.set_password(self.cleaned_data["senha"])
        self.user.save()


def codigo_para(user) -> str:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    return f"{uid}.{default_token_generator.make_token(user)}"


def link_para(request, user) -> str:
    return request.build_absolute_uri(reverse("nova_senha")) + "#" + codigo_para(user)


def usuario_do_codigo(codigo: str):
    """O usuário cujo código ainda vale, ou None (código errado, usado ou vencido)."""
    uid, _, token = (codigo or "").strip().partition(".")
    try:
        pk = urlsafe_base64_decode(uid).decode()
        user = get_user_model()._default_manager.get(pk=pk)
    except (ValueError, TypeError, OverflowError, get_user_model().DoesNotExist):
        return None
    if not user.is_active or not default_token_generator.check_token(user, token):
        return None
    return user


@never_cache
@sensitive_post_parameters("codigo", "senha")
@requer_recurso("login")
def nova_senha(request):
    if request.method == "POST" and "codigo" in request.POST:
        # Primeiro passo: o código que a página tirou do "#".
        if usuario_do_codigo(request.POST["codigo"]) is None:
            request.session.pop(SESSAO, None)
            return render(request, "registration/nova_senha.html", {"invalido": True},
                          status=400)
        request.session[SESSAO] = request.POST["codigo"].strip()
        return redirect("nova_senha")

    user = usuario_do_codigo(request.session.get(SESSAO, ""))
    if user is None:
        if SESSAO in request.session:
            request.session.pop(SESSAO)
            return render(request, "registration/nova_senha.html", {"invalido": True},
                          status=400)
        # Sem código na sessão: a página que lê o "#" e manda o código.
        return render(request, "registration/nova_senha.html", {"abrindo": True})

    form = SenhaNovaForm(user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()  # muda a senha: o código deixa de valer e as outras sessões caem
        request.session.pop(SESSAO, None)
        liberar_conta(request, user.get_username())
        login(request, user)
        if termo.precisa_aceitar(user):  # primeiro acesso na turma (ADR 0120)
            messages.success(request, "Senha salva. Falta só ler e aceitar o termo.")
        else:
            messages.success(request, "Senha nova salva. Você já está dentro.")
        # Conta nova da turma: as boas-vindas (o termo, se ligado, vem antes, pelo middleware).
        resposta = redirect(termo.primeiro_destino(user))
        lembrar_aparelho(request, resposta, user.get_username())
        return resposta
    return render(request, "registration/nova_senha.html", {"form": form, "usuario": user})
