"""Backup diário do banco no servidor (o app desktop tem o seu, em JSON; ADR 0023).

Uma cópia consistente por dia em AT_BACKUPS, guardando as mais recentes: com SQLite, pela
API de backup do SQLite (arquivo .db); com PostgreSQL, pelo pg_dump no formato próprio
(arquivo .dump, que volta com pg_restore; ADR 0095). Protege de erros e exclusões; para
perda do disco, copie a pasta para fora da máquina de vez em quando."""

from __future__ import annotations

import asyncio
import datetime as dt
import logging
import os
import sqlite3
import subprocess  # nosec B404 - só chama o pg_dump, com argumentos fixos
from pathlib import Path

from django.conf import settings
from django.core.management import call_command

log = logging.getLogger(__name__)


def backup_banco(pasta: Path, hoje: dt.date | None = None, guardar: int | None = None,
                 forcar: bool = False, origem: str | Path | None = None) -> Path | None:
    hoje = hoje or dt.date.today()
    guardar = guardar or settings.BACKUPS_GUARDADOS
    postgres = origem is None and settings.POSTGRES
    extensao = "dump" if postgres else "db"
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"academic_tracker-{hoje:%Y-%m-%d}.{extensao}"
    if destino.exists() and not forcar:
        return None
    tmp = destino.with_name(f".{destino.name}.tmp")
    tmp.unlink(missing_ok=True)
    if postgres:
        _pg_dump(settings.DATABASES["default"], tmp)
    else:
        _copia_sqlite(origem or settings.DATABASES["default"]["NAME"], tmp)
    os.replace(tmp, destino)
    for antigo in sorted(pasta.glob(f"academic_tracker-*.{extensao}"))[:-guardar]:
        antigo.unlink(missing_ok=True)
    return destino


def _copia_sqlite(origem: str | Path, tmp: Path) -> None:
    fonte = sqlite3.connect(origem)
    try:
        alvo = sqlite3.connect(tmp)
        try:
            fonte.backup(alvo)
        finally:
            alvo.close()
    finally:
        fonte.close()


def comando_pg_dump(banco: dict, arquivo: Path) -> tuple[list[str], dict[str, str]]:
    """Linha de comando e ambiente do pg_dump. A senha vai no ambiente, não na linha."""
    cmd = ["pg_dump", "--format=custom", "--no-owner", f"--file={arquivo}"]
    if banco.get("HOST"):
        cmd.append(f"--host={banco['HOST']}")
    if banco.get("PORT"):
        cmd.append(f"--port={banco['PORT']}")
    if banco.get("USER"):
        cmd.append(f"--username={banco['USER']}")
    cmd.append(str(banco["NAME"]))
    env = {**os.environ}
    if banco.get("PASSWORD"):
        env["PGPASSWORD"] = banco["PASSWORD"]
    return cmd, env


def _pg_dump(banco: dict, tmp: Path) -> None:
    cmd, env = comando_pg_dump(banco, tmp)
    try:
        # Argumentos fixos, vindos da configuração do servidor, sem shell.
        subprocess.run(  # noqa: S603  # nosec B603
            cmd, env=env, check=True, capture_output=True, timeout=600
        )
    except subprocess.CalledProcessError as erro:
        tmp.unlink(missing_ok=True)
        detalhe = erro.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"pg_dump falhou: {detalhe}") from erro
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def limpar_sessoes() -> None:
    """Apaga do banco as sessões vencidas: o Django não apaga sozinho, e cada uma guarda
    quem entrou e quando (roteiro de segurança e LGPD, guardar só o necessário)."""
    call_command("clearsessions")


async def laco_diario(intervalo: int = 3600) -> None:
    """Confere de hora em hora se o backup do dia existe e, uma vez por dia, limpa as
    sessões vencidas (roda junto com o servidor)."""
    pasta = Path(settings.BACKUPS_DIR)
    limpou_em = None
    while True:
        try:
            feito = await asyncio.to_thread(backup_banco, pasta)
            if feito:
                log.warning("backup diário gravado em %s", feito)
        except Exception:  # noqa: BLE001 - um erro de disco não derruba o servidor
            log.exception("falha no backup diário")
        hoje = dt.date.today()
        if limpou_em != hoje:
            try:
                await asyncio.to_thread(limpar_sessoes)
                limpou_em = hoje
            except Exception:  # noqa: BLE001 - idem: o servidor segue de pé
                log.exception("falha ao limpar as sessões vencidas")
        await asyncio.sleep(intervalo)
