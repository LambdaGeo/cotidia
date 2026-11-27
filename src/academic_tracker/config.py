"""Configuração lida de variáveis de ambiente."""

import os
import warnings
from dataclasses import dataclass

_CHAVE_DEV = "chave-de-desenvolvimento-troque-em-producao"


@dataclass(frozen=True)
class Config:
    database_url: str
    chave_secreta: str
    minutos_token: int = 60
    # Hosts aceitos pelo MCP (proteção contra DNS rebinding). Em produção, o domínio real.
    hosts_permitidos: tuple[str, ...] = ("127.0.0.1:*", "localhost:*")


def carregar_config() -> Config:
    chave = os.environ.get("AT_CHAVE_SECRETA", _CHAVE_DEV)
    if chave == _CHAVE_DEV:
        warnings.warn("AT_CHAVE_SECRETA não definida: usando chave de desenvolvimento", stacklevel=2)
    return Config(
        database_url=os.environ.get("AT_DATABASE_URL", "sqlite:///academic_tracker.db"),
        chave_secreta=chave,
        minutos_token=int(os.environ.get("AT_MINUTOS_TOKEN", "60")),
        hosts_permitidos=tuple(
            h.strip()
            for h in os.environ.get("AT_HOSTS_PERMITIDOS", "127.0.0.1:*,localhost:*").split(",")
            if h.strip()
        ),
    )
