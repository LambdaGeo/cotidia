"""Peças do modo desktop: armazenamento local, recuperação legada, backup diário
e espelho opcional no Obsidian.

As funções que mexem em arquivos não dependem do Django; as que leem o banco
(backup e espelho) recebem o usuário. O lançador (desktop/) monta tudo e guarda o
estado em `ESTADO`, que as páginas de configuração consultam."""

from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import sys
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path

NOME_BANCO = "academic-tracker.db"
NOME_TRAVA = "academic-tracker.trava"
# A pasta e a marca do espelho levam o nome do app, Cotidia (ADR 0113). Os nomes antigos
# continuam reconhecidos para limpar o espelho de quem já usava o app (veja espelhar).
PASTA_ESPELHO = "Cotidia"
PASTA_ESPELHO_ANTIGA = "Academic Tracker"
MARCA_ESPELHO = ("<!-- Gerado pelo Cotidia. Edite pelo app: "
                 "mudanças feitas aqui serão sobrescritas. -->")
MARCAS_ANTIGAS = ("<!-- Gerado pelo Academic Tracker. Edite pelo app: "
                  "mudanças feitas aqui serão sobrescritas. -->",)
BACKUPS_GUARDADOS = 30
PORTA_PADRAO = 8765


def agora() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def _ler_json(caminho: Path) -> dict:
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _gravar_json(caminho: Path, dados: dict) -> None:
    """Grava num temporário e troca de uma vez: quem lê nunca vê metade."""
    tmp = caminho.with_name(f".{caminho.name}.tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, caminho)


# --- Configuração -----------------------------------------------------------


def pasta_local() -> Path:
    """Onde ficam o banco de trabalho, a chave e a configuração desta máquina."""
    if os.environ.get("AT_PASTA_LOCAL"):
        base = Path(os.environ["AT_PASTA_LOCAL"])
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home())) / "AcademicTracker"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "AcademicTracker"
    else:
        dados = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        base = Path(dados) / "academic-tracker"
    base.mkdir(parents=True, exist_ok=True)
    return base


@dataclass
class Config:
    pasta_sincronizada: str = ""  # caminho legado, somente para recuperação explícita
    pasta_obsidian: str = ""
    porta: int = PORTA_PADRAO

    @classmethod
    def carregar(cls, local: Path) -> Config:
        dados = _ler_json(local / "config.json")
        campos = {k: v for k, v in dados.items() if k in cls.__dataclass_fields__}
        return cls(**campos)

    def salvar(self, local: Path) -> None:
        _gravar_json(local / "config.json", asdict(self))


def chave_secreta(local: Path) -> str:
    arquivo = local / "chave-secreta"
    if not arquivo.exists():
        import secrets

        arquivo.write_text(secrets.token_hex(32), encoding="utf-8")
        try:
            arquivo.chmod(0o600)
        except OSError:
            pass
    return arquivo.read_text(encoding="utf-8").strip()


def validar_pasta(caminho: str) -> str:
    """'' é aceito (desliga). Senão, precisa ser uma pasta existente."""
    caminho = caminho.strip()
    if not caminho:
        return ""
    p = Path(caminho).expanduser()
    if not p.is_absolute():
        raise ValueError("informe o caminho completo da pasta")
    if not p.is_dir():
        raise ValueError("a pasta não existe")
    return str(p)


# --- Acesso exclusivo ao banco local e recuperação legada -------------------


class TravaLocal:
    """Trava do sistema operacional, liberada inclusive ao morrer o processo.

    O arquivo permanece no disco: apagá-lo poderia criar duas travas independentes.
    """

    def __init__(self, local: Path):
        self.arquivo = local / "cotidia-local.lock"
        self.f = None

    def __enter__(self):
        f = self.arquivo.open("a+b")
        try:
            if f.tell() == 0:
                f.write(b"0")
                f.flush()
            f.seek(0)
            if sys.platform == "win32":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException:
            f.close()
            raise
        self.f = f
        return self

    def __exit__(self, *exc):
        if self.f is not None:
            self.f.close()
            self.f = None


def copiar_banco(origem: Path, destino: Path) -> None:
    """Cópia consistente e validada, sem criar ou modificar o banco de origem."""
    tmp = destino.with_name(f".{destino.name}.tmp")
    tmp.unlink(missing_ok=True)
    try:
        fonte = sqlite3.connect(origem.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            alvo = sqlite3.connect(tmp)
            try:
                fonte.backup(alvo)
                if alvo.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ValueError("cópia SQLite inválida")
            finally:
                alvo.close()
        finally:
            fonte.close()
        os.replace(tmp, destino)
    finally:
        tmp.unlink(missing_ok=True)


def recuperar_pasta_antiga(local: Path, config: Config) -> Path:
    """Recuperação solicitada pelo usuário, antes de abrir o Django.

    Nunca modifica a pasta antiga. Se já houver banco local, preserva uma cópia
    dele antes da troca. A mídia sempre esteve no diretório local.
    """
    if not config.pasta_sincronizada:
        raise ValueError("não há pasta antiga configurada")
    pasta = Path(config.pasta_sincronizada)
    origem = pasta / NOME_BANCO
    destino = local / "trabalho.db"
    if not origem.is_file() or origem.resolve() == destino.resolve():
        raise ValueError("banco da pasta antiga não encontrado ou inválido")
    dados = _ler_json(pasta / NOME_TRAVA)
    if (pasta / NOME_TRAVA).exists():
        try:
            batida = dt.datetime.fromisoformat(dados["batida"])
            ativa = agora() - batida <= dt.timedelta(minutes=10)
        except (KeyError, TypeError, ValueError):
            ativa = True
        if ativa:
            raise ValueError("feche o app antigo em todos os computadores antes de recuperar")
    # Não substituir um banco com arquivos auxiliares de uma conexão anterior.
    if any(destino.with_name(destino.name + s).exists() for s in ("-wal", "-shm", "-journal")):
        raise ValueError("há arquivos auxiliares SQLite locais; recupere o banco local primeiro")
    seguranca = local / "recuperacao"
    seguranca.mkdir(exist_ok=True)
    if destino.exists():
        copia = seguranca / f"antes-da-recuperacao-{agora():%Y%m%d-%H%M%S-%f}.db"
        copiar_banco(destino, copia)
    # Valida também que o arquivo é de uma instalação Django, não um SQLite arbitrário.
    candidato = seguranca / f"candidato-{agora():%Y%m%d-%H%M%S-%f}.db"
    try:
        copiar_banco(origem, candidato)
        con = sqlite3.connect(candidato)
        try:
            tabelas = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"django_migrations", "auth_user"}.issubset(tabelas):
                raise ValueError("o arquivo não parece ser um banco do Cotidia")
        finally:
            con.close()
        os.replace(candidato, destino)
    finally:
        candidato.unlink(missing_ok=True)
    return destino


# --- Backup diário ----------------------------------------------------------


def backup_diario(usuario, pasta: Path, hoje: dt.date | None = None) -> Path | None:
    """Um JSON por dia em pasta/backups, guardando os 30 mais recentes."""
    from .portabilidade import exportar_texto

    hoje = hoje or dt.date.today()
    destino_pasta = pasta / "backups"
    destino_pasta.mkdir(exist_ok=True)
    destino = destino_pasta / f"academic-tracker-{hoje:%Y-%m-%d}.json"
    if destino.exists():
        return None
    _gravar_json_texto(destino, exportar_texto(usuario))
    antigos = sorted(destino_pasta.glob("academic-tracker-*.json"))[:-BACKUPS_GUARDADOS]
    for a in antigos:
        a.unlink(missing_ok=True)
    return destino


def _gravar_json_texto(caminho: Path, texto: str) -> None:
    tmp = caminho.with_name(f".{caminho.name}.tmp")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, caminho)


# --- Espelho no Obsidian ----------------------------------------------------


def _gerado_pelo_app(arquivo: Path) -> bool:
    try:
        with arquivo.open(encoding="utf-8") as f:
            return f.readline().strip() in (MARCA_ESPELHO, *MARCAS_ANTIGAS)
    except (OSError, UnicodeDecodeError):
        return False


def _gravar_se_mudou(arquivo: Path, texto: str) -> bool:
    if arquivo.exists() and arquivo.read_text(encoding="utf-8") == texto:
        return False  # não regrava: evita tráfego no sincronizador
    _gravar_json_texto(arquivo, texto)
    return True


def espelhar(usuario, cofre: Path) -> int:
    """Reescreve as coleções em cofre/Cotidia/. Só apaga arquivos com a marca do app;
    notas da pessoa nunca são tocadas. Devolve quantos arquivos mudaram."""
    from .exportar_md import _escapar, _url, colecao_markdown, nome_de_arquivo
    from .models import Colecao

    destino = cofre / PASTA_ESPELHO
    destino.mkdir(exist_ok=True)
    usados = {"index"}
    gerados, mudados = set(), 0
    indice = [MARCA_ESPELHO, "", "# Coleções", ""]
    for c in Colecao.objects.filter(usuario=usuario).order_by("nome"):
        nome = nome_de_arquivo(c.nome, usados)
        gerados.add(nome)
        mudados += _gravar_se_mudou(destino / nome,
                                    f"{MARCA_ESPELHO}\n\n{colecao_markdown(c, usuario)}")
        n = c.entradas.count()
        indice.append(f"- [{_escapar(c.nome)}]({_url(nome)}) · {n} {'item' if n == 1 else 'itens'}")
    gerados.add("index.md")
    mudados += _gravar_se_mudou(destino / "index.md", "\n".join(indice) + "\n")
    for arquivo in destino.glob("*.md"):
        if arquivo.name not in gerados and _gerado_pelo_app(arquivo):
            arquivo.unlink()
            mudados += 1
    mudados += _limpar_espelho_antigo(cofre)
    return mudados


def _limpar_espelho_antigo(cofre: Path) -> int:
    """Tira da pasta antiga (Academic Tracker/) só o que o app gerou. Se sobrar alguma
    nota da pessoa, a pasta fica, com a nota."""
    antiga = cofre / PASTA_ESPELHO_ANTIGA
    if not antiga.is_dir():
        return 0
    apagados = 0
    for arquivo in antiga.glob("*.md"):
        if _gerado_pelo_app(arquivo):
            arquivo.unlink()
            apagados += 1
    try:
        antiga.rmdir()  # só sai se ficou vazia
    except OSError:
        pass
    return apagados


# --- Estado em execução e laço em segundo plano -----------------------------


@dataclass
class Estado:
    """Montado pelo lançador; as páginas de configuração leem daqui."""

    local: Path
    config: Config
    encerrar: object = None  # função chamada por "Encerrar"
    porta: int = 0  # a porta em uso (a preferida pode estar ocupada)
    avisos: list[str] = field(default_factory=list)
    ultimo_espelho: str = ""
    ultimo_backup: str = ""
    sujo_espelho: bool = True

    def marcar_mudanca(self) -> None:
        self.sujo_espelho = True


ESTADO: Estado | None = None


class Tarefas(threading.Thread):
    """Em segundo plano: backup diário local e espelho opcional."""
    INTERVALO = 3

    def __init__(self, estado: Estado, usuario_id: int):
        super().__init__(name="academic-tracker-tarefas", daemon=True)
        self.estado = estado
        self.usuario_id = usuario_id
        self.parar_evento = threading.Event()
        self.ultimo_dia_backup: dt.date | None = None

    def _usuario(self):
        from django.contrib.auth import get_user_model

        return get_user_model().objects.get(id=self.usuario_id)

    def passo(self) -> None:
        from django.db import close_old_connections

        e = self.estado
        close_old_connections()
        try:
            hoje = dt.date.today()
            if self.ultimo_dia_backup != hoje:
                backup_diario(self._usuario(), e.local, hoje)
                banco = e.local / "trabalho.db"
                if banco.is_file():
                    from .backup import backup_banco

                    backup_banco(e.local / "backups", hoje, guardar=BACKUPS_GUARDADOS, origem=banco)
                self.ultimo_dia_backup = hoje
                e.ultimo_backup = agora().isoformat()
            if e.config.pasta_obsidian and e.sujo_espelho:
                e.sujo_espelho = False
                espelhar(self._usuario(), Path(e.config.pasta_obsidian))
                e.ultimo_espelho = agora().isoformat()
        except Exception as erro:  # noqa: BLE001 - o laço não pode morrer por um erro de disco
            aviso = f"Falha no backup local ou no espelho: {erro}"
            if aviso not in e.avisos:
                e.avisos.append(aviso)
        finally:
            close_old_connections()

    def run(self) -> None:
        while not self.parar_evento.wait(self.INTERVALO):
            self.passo()

    def parar(self) -> None:
        self.parar_evento.set()
        if self.is_alive():
            self.join()
        self.passo()


def conectar_sinais() -> None:
    """Gravações nos modelos marcam o espelho opcional para atualização."""
    from django.db.models.signals import m2m_changed, post_delete, post_save

    def ao_mudar(sender, **_):
        if ESTADO is not None and getattr(sender, "_meta", None) and \
                sender._meta.app_label in ("tracker", "auth"):
            ESTADO.marcar_mudanca()

    for sinal in (post_save, post_delete, m2m_changed):
        sinal.connect(ao_mudar, weak=False, dispatch_uid=f"desktop-{id(sinal)}")
