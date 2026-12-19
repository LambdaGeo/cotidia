"""Login com limite de tentativas erradas (ADR 0098).

Três contagens, cada uma num prazo de AT_LOGIN_BLOQUEIO_MINUTOS:

- a conta, vinda deste endereço (AT_LOGIN_TENTATIVAS, 5): o erro comum de quem esqueceu a
  senha; bloqueia só essa pessoa nesse endereço;
- a conta, de qualquer endereço (AT_LOGIN_TENTATIVAS_CONTA, 20): quem tenta adivinhar a
  senha de alguém trocando de endereço;
- o endereço, em qualquer conta (AT_LOGIN_TENTATIVAS_IP, 50): quem testa muitas contas. É
  folgado porque uma turma inteira pode sair pelo mesmo IP da universidade.

Atingido um limite, o login fica pausado até o fim do prazo, contado a partir do erro que
o atingiu. Fica no cache em memória do processo (um processo do uvicorn basta);
reiniciar o app zera tudo.

Aparelho conhecido (ADR 0123): na rede da universidade a turma inteira sai pelo mesmo
endereço, e 5 senhas erradas de um colega pausariam o login da vítima ali. Por isso, quem
já entrou neste navegador recebe um cookie assinado com o nome da conta. Com ele, as três
contagens acima não valem: conta um limite só daquela conta nos aparelhos conhecidos, que
quem tenta adivinhar a senha não consegue mexer sem já ter entrado como ela.

O endereço vem de ip_do_cliente: atrás do `tailscale serve`/Funnel, toda requisição chega
do proxy, e o endereço de verdade está no X-Forwarded-For. Só acreditamos nesse cabeçalho
quando quem conectou é um proxy de AT_PROXIES_CONFIAVEIS."""

import datetime as dt
import ipaddress
import time

from django.conf import settings
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.utils import timezone


def _confiavel(ip: str) -> bool:
    try:
        endereco = ipaddress.ip_address(ip)
    except ValueError:
        return False
    redes = [ipaddress.ip_network(r.strip(), strict=False)
             for r in settings.PROXIES_CONFIAVEIS if r.strip()]
    return any(endereco in rede for rede in redes)


def ip_do_cliente(request) -> str:
    """O endereço de quem fez a requisição, atravessando só proxies confiáveis.

    Lê o X-Forwarded-For da direita para a esquerda: cada proxy confiável acrescenta à
    direita o endereço de quem falou com ele; o primeiro que não é proxy confiável é o
    cliente. O que vem antes dele pode ter sido escrito pelo próprio cliente e é ignorado."""
    ip = request.META.get("REMOTE_ADDR", "")
    if not _confiavel(ip):
        return ip
    for anterior in reversed(request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")):
        anterior = anterior.strip()
        try:
            ipaddress.ip_address(anterior)
        except ValueError:
            break  # cabeçalho estragado: fica o último endereço válido
        ip = anterior
        if not _confiavel(anterior):
            break
    return ip


COOKIE_APARELHO = "at_aparelho"
_SAL_APARELHO = "tracker.login.aparelho"
_CONTAS_POR_APARELHO = 5  # computador de laboratório: as últimas contas que entraram


def _contas_do_aparelho(request) -> list[str]:
    valor = request.get_signed_cookie(COOKIE_APARELHO, default="", salt=_SAL_APARELHO)
    return [c for c in valor.split(",") if c]


def lembrar_aparelho(request, resposta, username: str) -> None:
    """Entrou com a senha certa: este navegador passa a ser conhecido para esta conta."""
    usuario = username.strip().lower()[:150]
    contas = [usuario] + [c for c in _contas_do_aparelho(request) if c != usuario]
    resposta.set_signed_cookie(
        COOKIE_APARELHO, ",".join(contas[:_CONTAS_POR_APARELHO]), salt=_SAL_APARELHO,
        max_age=365 * 24 * 3600, httponly=True, samesite="Lax",
        secure=settings.SESSION_COOKIE_SECURE)


def _limites(request) -> list[tuple[str, str, int]]:
    """(tipo, chave, limite) que valem para esta tentativa: "par" é conta + endereço."""
    usuario = (request.POST.get("username") or "").strip().lower()[:150]
    if usuario and usuario in _contas_do_aparelho(request):
        return [("aparelho", f"u:{usuario}:aparelho", settings.LOGIN_TENTATIVAS)]
    ip = ip_do_cliente(request)
    limites = [("ip", f"ip:{ip}", settings.LOGIN_TENTATIVAS_IP)]
    if usuario:
        limites += [
            ("par", f"u:{usuario}:ip:{ip}", settings.LOGIN_TENTATIVAS),
            ("conta", f"u:{usuario}", settings.LOGIN_TENTATIVAS_CONTA),
        ]
    return limites


def bloqueio(request) -> tuple[str, float] | None:
    """(tipo, fim em segundos desde a época) do bloqueio mais longo que vale, ou None."""
    achados = []
    for tipo, chave, _ in _limites(request):
        fim = cache.get(f"login-bloqueio:{chave}")
        if fim and fim > time.time():
            achados.append((fim, tipo))
    if not achados:
        return None
    fim, tipo = max(achados)
    return tipo, fim


def registrar_falha(request) -> int | None:
    """Conta o erro. Devolve quantas tentativas ainda restam nesta conta, neste endereço."""
    prazo = settings.LOGIN_BLOQUEIO_MINUTOS * 60
    restam = None
    for tipo, chave, limite in _limites(request):
        contagem = f"login-falhas:{chave}"
        if cache.add(contagem, 1, prazo):
            falhas = 1
        else:
            try:
                falhas = cache.incr(contagem)
            except ValueError:  # expirou entre o add e o incr
                cache.set(contagem, 1, prazo)
                falhas = 1
        if falhas >= limite:
            cache.set(f"login-bloqueio:{chave}", time.time() + prazo, prazo)
            cache.delete(contagem)
        if tipo in ("par", "aparelho"):
            restam = max(limite - falhas, 0)
    return restam


def limpar(request) -> None:
    """Acertou a senha: zera as contagens da conta (a do endereço continua)."""
    chaves = [chave for tipo, chave, _ in _limites(request) if tipo != "ip"]
    cache.delete_many([f"login-falhas:{c}" for c in chaves])


def liberar_conta(request, username: str) -> None:
    """A senha foi redefinida por um link do administrador (ADR 0099): tira a pausa da conta
    e a deste endereço com ela. As pausas da conta em outros endereços expiram sozinhas."""
    usuario = username.strip().lower()[:150]
    ip = ip_do_cliente(request)
    chaves = [f"u:{usuario}", f"u:{usuario}:ip:{ip}", f"u:{usuario}:aparelho"]
    cache.delete_many([f"login-{tipo}:{c}" for c in chaves for tipo in ("falhas", "bloqueio")])


def mensagem_de_bloqueio(tipo: str, fim: float) -> str:
    hora = timezone.localtime(dt.datetime.fromtimestamp(fim, tz=dt.UTC))
    quando = f"às {hora:%H:%M}"
    if tipo == "ip":
        return ("Muitas tentativas de login erradas vieram desta rede. Por segurança, o login "
                f"daqui está pausado até {quando}.")
    return ("Muitas tentativas erradas para esta conta. Por segurança, o login dela está "
            f"pausado até {quando}. Se esqueceu a senha, peça a quem administra este "
            "Cotidia um link para criar uma nova.")


class EntrarComLimite(LoginView):
    def post(self, request, *args, **kwargs):
        achado = bloqueio(request)
        if achado:
            # Nem confere a senha: o formulário volta vazio, com o aviso.
            contexto = self.get_context_data(form=self.form_class(request),
                                             bloqueio=mensagem_de_bloqueio(*achado))
            return self.render_to_response(contexto, status=429)
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        restam = registrar_falha(self.request)
        achado = bloqueio(self.request)
        if achado:
            contexto = self.get_context_data(form=form, bloqueio=mensagem_de_bloqueio(*achado))
            return self.render_to_response(contexto, status=429)
        contexto = self.get_context_data(form=form)
        if restam is not None and restam <= 2:
            contexto["restam"] = restam
            contexto["minutos_bloqueio"] = settings.LOGIN_BLOQUEIO_MINUTOS
        return self.render_to_response(contexto)

    def form_valid(self, form):
        limpar(self.request)
        resposta = super().form_valid(form)
        lembrar_aparelho(self.request, resposta, form.get_user().get_username())
        return resposta
