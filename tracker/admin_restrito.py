"""O /admin só abre das redes de AT_ADMIN_REDES (ADR 0117).

Fora delas, a resposta é 404, como se o endereço não existisse: quem procura o admin não
descobre nem que ele está ali. Sem AT_ADMIN_REDES, nada muda. O endereço de quem acessa vem
de ip_do_cliente (ADR 0098), que só acredita no X-Forwarded-For de um proxy confiável."""

import ipaddress

from django.conf import settings
from django.http import Http404

from .login import ip_do_cliente


def dentro_das_redes(ip: str, redes: list[str]) -> bool:
    try:
        endereco = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(endereco in ipaddress.ip_network(r, strict=False) for r in redes)


class AdminRestrito:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        redes = settings.ADMIN_REDES
        if redes and (request.path_info + "/").startswith(f"/{settings.ADMIN_CAMINHO}/"):
            if not dentro_das_redes(ip_do_cliente(request), redes):
                raise Http404
        return self.get_response(request)
