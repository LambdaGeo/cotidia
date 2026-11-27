"""Monta a aplicação: API em /api, MCP em /mcp, páginas públicas em /u/{username}."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from mcp.server.transport_security import TransportSecuritySettings
from sqlalchemy.engine import Engine
from sqlmodel import SQLModel, create_engine

from . import __version__, api, servicos, web
from .config import Config, carregar_config
from .crossref import BuscaMetadados, buscar_no_crossref
from .servidor_mcp import criar_servidor_mcp

_STATUS_HTTP = {
    servicos.NaoEncontrado: 404,
    servicos.Conflito: 409,
    servicos.Invalido: 422,
    servicos.Proibido: 403,
    servicos.CredenciaisInvalidas: 401,
}


def criar_app(
    config: Config | None = None,
    engine: Engine | None = None,
    buscar_metadados: BuscaMetadados = buscar_no_crossref,
) -> FastAPI:
    config = config or carregar_config()
    engine = engine or create_engine(
        config.database_url, connect_args={"check_same_thread": False}
    )
    SQLModel.metadata.create_all(engine)

    mcp = criar_servidor_mcp(engine, lambda: app.state.buscar_metadados)
    mcp_app = mcp.streamable_http_app(
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            allowed_hosts=list(config.hosts_permitidos)
        ),
    )

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI):
        async with mcp.session_manager.run():
            yield

    app = FastAPI(title="Academic Tracker", version=__version__, lifespan=ciclo_de_vida)
    app.state.config = config
    app.state.engine = engine
    app.state.buscar_metadados = buscar_metadados

    @app.exception_handler(servicos.ErroDominio)
    async def erro_de_dominio(_: Request, exc: servicos.ErroDominio):
        return JSONResponse({"detail": str(exc)}, status_code=_STATUS_HTTP.get(type(exc), 400))

    app.include_router(api.router)
    app.include_router(web.router)
    app.mount("/mcp", mcp_app)
    return app


def app_padrao() -> FastAPI:
    """Ponto de entrada para `uvicorn academic_tracker.main:app_padrao --factory`."""
    return criar_app()
