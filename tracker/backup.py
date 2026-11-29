"""Backup diário do banco no servidor (o app desktop tem o seu, em JSON; ADR 0023).

Uma cópia consistente por dia (API de backup do SQLite), em AT_BACKUPS, guardando as
mais recentes. Protege de erros e exclusões; para perda do disco, copie a pasta para
fora da máquina de vez em quando."""

from __future__ import annotations

import asyncio
import datetime as dt
import logging
import os
import sqlite3
from pathlib import Path

from django.conf import settings

log = logging.getLogger(__name__)


def backup_banco(pasta: Path, hoje: dt.date | None = None, guardar: int | None = None,
                 forcar: bool = False, origem: str | Path | None = None) -> Path | None:
    hoje = hoje or dt.date.today()
    guardar = guardar or settings.BACKUPS_GUARDADOS
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"academic_tracker-{hoje:%Y-%m-%d}.db"
    if destino.exists() and not forcar:
        return None
    tmp = destino.with_name(f".{destino.name}.tmp")
    tmp.unlink(missing_ok=True)
    fonte = sqlite3.connect(origem or settings.DATABASES["default"]["NAME"])
    try:
        alvo = sqlite3.connect(tmp)
        try:
            fonte.backup(alvo)
        finally:
            alvo.close()
    finally:
        fonte.close()
    os.replace(tmp, destino)
    for antigo in sorted(pasta.glob("academic_tracker-*.db"))[:-guardar]:
        antigo.unlink(missing_ok=True)
    return destino


async def laco_diario(intervalo: int = 3600) -> None:
    """Confere de hora em hora se o backup do dia existe (roda junto com o servidor)."""
    pasta = Path(settings.BACKUPS_DIR)
    while True:
        try:
            feito = await asyncio.to_thread(backup_banco, pasta)
            if feito:
                log.warning("backup diário gravado em %s", feito)
        except Exception:  # noqa: BLE001 - um erro de disco não derruba o servidor
            log.exception("falha no backup diário")
        await asyncio.sleep(intervalo)
