"""Aplicação ASGI: o Django e, ao lado, o backup diário e os avisos do cronômetro.

Rode com: uvicorn config.asgi:application
O servidor MCP que morava em /mcp/ saiu do código (ADR 0074); está no ramo mcp-arquivado.
"""

import asyncio
import os

from django.conf import settings
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
# Pelo uvicorn (servidor, Docker, app desktop), o modo de depuração só liga se pedido com
# AT_DEBUG=1: quem sobe o servidor sem configurar nada não expõe páginas de erro com
# detalhes, e o app recusa a chave de desenvolvimento. O runserver e os testes não passam
# por aqui e continuam com DEBUG ligado por padrão.
os.environ.setdefault("AT_DEBUG", "0")
django_app = get_asgi_application()


async def application(scope, receive, send):
    """O Django responde às requisições; o ciclo de vida (lifespan) liga o backup diário
    do servidor e os avisos do cronômetro por push (ADR 0093). O app desktop tem o seu
    próprio backup (ADR 0023)."""
    if scope["type"] != "lifespan":
        await django_app(scope, receive, send)
        return
    tarefas = []
    while True:
        msg = await receive()
        if msg["type"] == "lifespan.startup":
            if settings.BACKUPS_DIR and not settings.RECURSOS.get("desktop"):
                from tracker.backup import laco_diario

                tarefas.append(asyncio.create_task(laco_diario()))
            if settings.RECURSOS.get("avisos"):
                from tracker.avisos import laco

                tarefas.append(asyncio.create_task(laco()))
            await send({"type": "lifespan.startup.complete"})
        elif msg["type"] == "lifespan.shutdown":
            for tarefa in tarefas:
                tarefa.cancel()
            await send({"type": "lifespan.shutdown.complete"})
            return
