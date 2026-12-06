"""Aplicação ASGI: Django em /, servidor MCP em /mcp/.

Rode com: uvicorn config.asgi:application
(`manage.py runserver` também funciona, mas só serve a parte web, sem o MCP.)
"""

import asyncio
import contextlib
import os

from django.conf import settings
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django_app = get_asgi_application()  # configura o Django antes de importar os modelos

from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402
from starlette.applications import Starlette  # noqa: E402
from starlette.routing import Mount  # noqa: E402

from tracker.servidor_mcp import criar_servidor_mcp  # noqa: E402


def criar_aplicacao() -> Starlette:
    mcp = criar_servidor_mcp()
    # Proteção contra DNS rebinding: o MCP só aceita os mesmos hosts que o Django.
    hosts = [p for h in settings.ALLOWED_HOSTS for p in (h, f"{h}:*")]
    mcp_app = mcp.streamable_http_app(
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(allowed_hosts=hosts),
    )

    @contextlib.asynccontextmanager
    async def ciclo_de_vida(_):
        # Backup diário do servidor; o app desktop tem o seu próprio (ADR 0023).
        tarefa = None
        if settings.BACKUPS_DIR and not settings.RECURSOS.get("desktop"):
            from tracker.backup import laco_diario

            tarefa = asyncio.create_task(laco_diario())
        async with mcp.session_manager.run():
            yield
        if tarefa:
            tarefa.cancel()

    # Sem o recurso "ia" (AT_IA=0, o padrão; ADR 0074), /mcp/ nem existe.
    rotas = [Mount("/", app=django_app)]
    if settings.RECURSOS.get("ia"):
        rotas.insert(0, Mount("/mcp", app=mcp_app))
    return Starlette(routes=rotas, lifespan=ciclo_de_vida)


application = criar_aplicacao()
