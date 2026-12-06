"""Aplicação ASGI: o Django e, ao lado, o backup diário do servidor.

Rode com: uvicorn config.asgi:application
O servidor MCP que morava em /mcp/ saiu do código (ADR 0074); está no ramo mcp-arquivado.
"""

import asyncio
import os

from django.conf import settings
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django_app = get_asgi_application()


async def application(scope, receive, send):
    """O Django responde às requisições; o ciclo de vida (lifespan) liga o backup diário
    do servidor. O app desktop tem o seu próprio backup (ADR 0023)."""
    if scope["type"] != "lifespan":
        await django_app(scope, receive, send)
        return
    tarefa = None
    while True:
        msg = await receive()
        if msg["type"] == "lifespan.startup":
            if settings.BACKUPS_DIR and not settings.RECURSOS.get("desktop"):
                from tracker.backup import laco_diario

                tarefa = asyncio.create_task(laco_diario())
            await send({"type": "lifespan.startup.complete"})
        elif msg["type"] == "lifespan.shutdown":
            if tarefa:
                tarefa.cancel()
            await send({"type": "lifespan.shutdown.complete"})
            return
