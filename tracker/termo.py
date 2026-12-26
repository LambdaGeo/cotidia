"""Termo de participação (ADR 0120).

Com AT_TERMO=1, o Cotidia mostra um termo curto em /termo e pede o aceite antes de qualquer
outra tela: no primeiro acesso, logo depois de criar a senha pelo link, e de novo quando o
texto muda. O aceite fica registrado com a versão e a data (AceiteTermo).

A versão aceita é VERSAO_TEXTO mais um resumo dos campos de settings.TERMO (disciplina,
período, contato). Assim, mudar um campo no ambiente já pede o aceite de novo, sem mexer no
código. Mudou o texto do template? Suba VERSAO_TEXTO.

Com AT_TERMO_ARQUIVO, o texto vem de um arquivo do servidor (adendo da ADR 0120), e a versão
troca VERSAO_TEXTO por um resumo do conteúdo: editar o arquivo pede o aceite de novo.

Quem é da equipe (is_staff) não precisa aceitar: é quem administra a turma."""

import datetime as dt
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode

from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core import checks
from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import redirect, render
from django.template import TemplateSyntaxError, engines
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache

from .models import AceiteTermo, Registro
from .recursos import ligado, requer_recurso
from .rotulos import SemDoisPontos

# 2: "Até quando" leva à página Leve seus dados (ADR 0121). 3: sem o nome de quem mantém o
# servidor; um texto próprio vai em AT_TERMO_ARQUIVO.
VERSAO_TEXTO = "3"
# Dias antes do fim em que o app avisa a turma que as contas vão ser apagadas.
DIAS_DE_AVISO = 7
SESSAO = "_termo_versao"

# Telas que abrem sem o aceite: ler o termo, aceitar, sair e os direitos de exportar e
# apagar a conta (a pessoa pode sair sem aceitar nada).
LIVRES = {
    "termo", "aceitar_termo", "sair", "entrar", "nova_senha", "apagar_conta", "exportar",
    "levar_dados", "cartoes_anki", "caderno_md",
    "exportar_sessoes_csv", "exportar_sessoes_ics", "manifesto", "service_worker", "offline",
}


def _data(texto: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def campos() -> dict:
    """Os campos do texto, já prontos para o template (vazio vira None: "[a definir]")."""
    t = settings.TERMO
    return {
        "disciplina": t.get("disciplina") or None,
        "inicio": _data(t.get("inicio", "")),
        "fim": _data(t.get("fim", "")),
        "contato": t.get("contato") or None,
    }


def _resumo(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()[:8]


_lido: dict = {}


def texto_do_arquivo() -> str | None:
    """O conteúdo de AT_TERMO_ARQUIVO, ou None sem ele. Relido quando o arquivo muda."""
    caminho = getattr(settings, "TERMO_ARQUIVO", "")
    if not caminho:
        return None
    try:
        quando = Path(caminho).stat().st_mtime_ns
        if _lido.get("chave") != (caminho, quando):
            _lido.update(chave=(caminho, quando),
                         texto=Path(caminho).read_text(encoding="utf-8"))
    except OSError as erro:
        raise ImproperlyConfigured(
            f"AT_TERMO_ARQUIVO aponta para um arquivo que não dá para ler: {caminho}") from erro
    return _lido["texto"]


def rotulo_versao() -> str:
    """A versão do texto, como aparece na página: o número do app ou o resumo do arquivo."""
    texto = texto_do_arquivo()
    return VERSAO_TEXTO if texto is None else _resumo(texto)


def versao_atual() -> str:
    resumo = _resumo(json.dumps(settings.TERMO, sort_keys=True))
    return f"{rotulo_versao()}-{resumo}"


def texto_proprio(request):
    """O texto do arquivo já montado (com os campos), ou None para usar o texto do app."""
    texto = texto_do_arquivo()
    if texto is None:
        return None
    return engines["django"].from_string(texto).render({"t": campos()}, request)


@checks.register()
def conferir_arquivo(app_configs=None, **kwargs):
    """Avisa já no migrate se AT_TERMO_ARQUIVO não abre ou não monta."""
    if not ligado("termo") or not getattr(settings, "TERMO_ARQUIVO", ""):
        return []
    try:
        engines["django"].from_string(texto_do_arquivo())
    except ImproperlyConfigured as erro:
        return [checks.Error(str(erro), id="tracker.E001")]
    except TemplateSyntaxError as erro:
        return [checks.Error(f"AT_TERMO_ARQUIVO não monta: {erro}", id="tracker.E002")]
    return []


def precisa_aceitar(user) -> bool:
    return (ligado("termo") and user.is_authenticated and not user.is_staff
            and not user.aceites_termo.filter(versao=versao_atual()).exists())


def aceite_atual(user):
    if not user.is_authenticated:
        return None
    return user.aceites_termo.filter(versao=versao_atual()).first()


def aviso_encerramento() -> dt.date | None:
    """A data de fim, quando faltam DIAS_DE_AVISO dias ou menos (ou ela já passou)."""
    fim = campos()["fim"]
    if fim and timezone.localdate() >= fim - dt.timedelta(days=DIAS_DE_AVISO):
        return fim
    return None


class ExigeTermo:
    """Leva ao aceite quem entrou e ainda não aceitou a versão atual do termo."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not ligado("termo") or not request.user.is_authenticated or request.user.is_staff:
            return None
        nome = request.resolver_match.url_name if request.resolver_match else None
        if nome in LIVRES or request.path.startswith(f"/{settings.ADMIN_CAMINHO}/"):
            return None
        versao = versao_atual()
        if request.session.get(SESSAO) == versao:
            return None
        if request.user.aceites_termo.filter(versao=versao).exists():
            request.session[SESSAO] = versao
            return None
        destino = reverse("aceitar_termo")
        if request.method == "GET":
            destino += "?" + urlencode({"proximo": request.get_full_path()})
        return redirect(destino)


class AceiteForm(SemDoisPontos, forms.Form):
    aceito = forms.BooleanField(
        label="Li e aceito o termo de participação.",
        error_messages={"required": "Marque para continuar."})
    maior_idade = forms.BooleanField(
        label="Tenho 18 anos ou mais.",
        error_messages={"required": "Marque para continuar. O Cotidia é só para maiores de 18."})


def primeiro_destino(usuario) -> str:
    """Quem ainda não tem nada na lista começa pelas quatro perguntas de boas-vindas; os
    outros, pelo Início. Vale para o aluno da turma, que não passa pelo cadastro."""
    return "inicio" if Registro.objects.filter(usuario=usuario).exists() else "boas_vindas"


def proximo_do_aceite(usuario, proximo: str) -> str:
    if proximo and proximo != reverse("inicio"):
        return proximo
    return primeiro_destino(usuario)


@requer_recurso("termo")
def termo(request):
    return render(request, "tracker/termo.html", {
        "t": campos(), "versao": rotulo_versao(), "aceite": aceite_atual(request.user),
        "texto_proprio": texto_proprio(request)})


@never_cache
@requer_recurso("termo")
@login_required
def aceitar_termo(request):
    proximo = request.POST.get("proximo") or request.GET.get("proximo") or ""
    if not url_has_allowed_host_and_scheme(proximo, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        proximo = ""
    if not precisa_aceitar(request.user):
        return redirect(proximo or "inicio")
    form = AceiteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        versao = versao_atual()
        AceiteTermo.objects.get_or_create(usuario=request.user, versao=versao)
        request.session[SESSAO] = versao
        return redirect(proximo_do_aceite(request.user, proximo))
    return render(request, "tracker/aceitar_termo.html", {
        "form": form, "t": campos(), "proximo": proximo, "versao": rotulo_versao(),
        "texto_proprio": texto_proprio(request),
        "ja_aceitou_antes": request.user.aceites_termo.exists()})


def apagaveis(manter=()):
    """Contas que o encerramento da turma apaga: todas, menos a equipe e as listadas."""
    from django.contrib.auth import get_user_model

    return (get_user_model().objects.filter(is_staff=False, is_superuser=False)
            .exclude(username__in=list(manter)).order_by("username"))
