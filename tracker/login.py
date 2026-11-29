"""Login com limite de tentativas erradas.

Depois de AT_LOGIN_TENTATIVAS erros para o mesmo usuário (ou quatro vezes isso vindo do
mesmo endereço) em AT_LOGIN_BLOQUEIO_MINUTOS, novas tentativas são recusadas até o prazo
acabar. Fica no cache em memória do processo, suficiente para um servidor de um processo;
reiniciar o app zera a contagem."""

from django.conf import settings
from django.contrib.auth.views import LoginView
from django.core.cache import cache


def _chaves(request) -> list[tuple[str, int]]:
    limite = settings.LOGIN_TENTATIVAS
    usuario = (request.POST.get("username") or "").strip().lower()[:150]
    ip = request.META.get("REMOTE_ADDR", "")
    chaves = [(f"login-falhas:ip:{ip}", limite * 4)]
    if usuario:
        chaves.append((f"login-falhas:u:{usuario}", limite))
    return chaves


def bloqueado(request) -> bool:
    return any((cache.get(k) or 0) >= limite for k, limite in _chaves(request))


def registrar_falha(request) -> None:
    prazo = settings.LOGIN_BLOQUEIO_MINUTOS * 60
    for chave, _ in _chaves(request):
        if not cache.add(chave, 1, prazo):
            try:
                cache.incr(chave)
            except ValueError:  # expirou entre o add e o incr
                cache.set(chave, 1, prazo)


def limpar(request) -> None:
    cache.delete_many([k for k, _ in _chaves(request) if ":u:" in k])


class EntrarComLimite(LoginView):
    def post(self, request, *args, **kwargs):
        if bloqueado(request):
            # Nem confere a senha: o formulário volta vazio, com o aviso.
            aviso = (f"Muitas tentativas erradas. Espere {settings.LOGIN_BLOQUEIO_MINUTOS} "
                     "minutos e tente de novo.")
            contexto = self.get_context_data(form=self.form_class(request), bloqueio=aviso)
            return self.render_to_response(contexto, status=429)
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        registrar_falha(self.request)
        return super().form_invalid(form)

    def form_valid(self, form):
        limpar(self.request)
        return super().form_valid(form)
