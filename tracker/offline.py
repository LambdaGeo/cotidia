"""Uso sem rede (ADR 0133).

Três peças, todas pequenas:

- **Fila no aparelho:** as respostas da revisão e o tempo da rodada vão por uma fila no
  navegador (static/tracker/fila.js). Sem rede, ou com o login vencido, ficam guardados e
  vão quando a rede volta. O servidor recebe a hora em que aconteceram (`quando_ms`) e um
  identificador de envio, para não contar duas vezes.
- **Cópia das páginas lidas:** o service worker guarda uma cópia das páginas marcadas com
  `@guardar_offline` e mostra a cópia só quando a rede falha. Desliga com AT_OFFLINE=0.
- **Marca da conta:** toda página de quem entrou leva o cabeçalho `X-Cotidia-Conta` (um
  resumo que não revela o usuário). O service worker apaga as cópias quando a conta muda ou
  quando chega uma página de quem saiu, e a fila só envia itens da própria conta.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from functools import wraps

from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone
from django.utils.crypto import salted_hmac

CABECALHO_CONTA = "X-Cotidia-Conta"
CABECALHO_GUARDAR = "X-Cotidia-Guardar"
# Uma resposta ou um tempo guardado no aparelho vale por até 7 dias; mais velho, o servidor
# ignora (a fila do navegador também descarta).
DIAS_NA_FILA = 7


def marca_conta(usuario) -> str:
    """Um resumo curto da conta: igual para a mesma pessoa, sem revelar o id."""
    if not getattr(usuario, "is_authenticated", False):
        return ""
    resumo = salted_hmac("cotidia-conta-offline", str(usuario.pk), algorithm="sha256")
    return resumo.hexdigest()[:16]


def guardar_offline(view):
    """Marca a página como de leitura: o service worker pode guardar uma cópia dela."""

    @wraps(view)
    def envolvida(request, *args, **kwargs):
        resposta = view(request, *args, **kwargs)
        if (request.method == "GET" and resposta.status_code == 200
                and request.user.is_authenticated):
            resposta[CABECALHO_GUARDAR] = "1"
        return resposta

    return envolvida


def login_json(view):
    """Como login_required, mas para os envios da fila: sem login, 401 em JSON em vez de
    mandar para a página de entrar (que o navegador leria como "deu certo")."""

    @wraps(view)
    def envolvida(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"erro": "login"}, status=401)
        return view(request, *args, **kwargs)

    return envolvida


def quando(request, agora: datetime | None = None) -> tuple[datetime, bool]:
    """A hora em que a coisa aconteceu, mandada pela fila em milissegundos (`quando_ms`).

    Devolve (hora, valida). Sem o campo, é agora. No futuro (relógio adiantado), vira agora.
    Mais velha que DIAS_NA_FILA, `valida` é False e o envio é ignorado."""
    agora = agora or timezone.now()
    try:
        ms = int(request.POST.get("quando_ms") or 0)
    except ValueError:
        ms = 0
    if not ms:
        return agora, True
    try:
        hora = datetime.fromtimestamp(ms / 1000, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return agora, False
    if hora > agora:
        return agora, True
    return hora, hora >= agora - timedelta(days=DIAS_NA_FILA)


class MarcaConta:
    """Põe a marca da conta nas páginas HTML (vazia para quem não entrou)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        resposta = self.get_response(request)
        if resposta.get("Content-Type", "").startswith("text/html"):
            usuario = getattr(request, "user", None)
            resposta[CABECALHO_CONTA] = marca_conta(usuario) if usuario else ""
        return resposta


def paginas_ligadas() -> bool:
    return bool(getattr(settings, "OFFLINE_PAGINAS", True))
