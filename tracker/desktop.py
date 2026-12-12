"""Peças do modo desktop (ADRs 0022 e 0023): configuração, trava, sincronização por
pasta, backup diário e espelho no Obsidian.

As funções que mexem em arquivos não dependem do Django; as que leem o banco
(backup e espelho) recebem o usuário. O lançador (desktop/) monta tudo e guarda o
estado em `ESTADO`, que as páginas de configuração consultam."""

from __future__ import annotations

import datetime as dt
import json
import os
import socket
import sqlite3
import sys
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

NOME_BANCO = "academic-tracker.db"
NOME_ESTADO = "estado.json"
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


def maquina() -> str:
    return socket.gethostname() or "computador"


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
    pasta_sincronizada: str = ""
    pasta_obsidian: str = ""
    porta: int = PORTA_PADRAO

    @classmethod
    def carregar(cls, local: Path) -> Config:
        dados = _ler_json(local / "config.json")
        campos = {k: v for k, v in dados.items() if k in cls.__dataclass_fields__}
        return cls(**campos)

    def salvar(self, local: Path) -> None:
        _gravar_json(local / "config.json", asdict(self))

    @property
    def existe_sincronizada(self) -> bool:
        return bool(self.pasta_sincronizada) and Path(self.pasta_sincronizada).is_dir()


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


# --- Trava ------------------------------------------------------------------


@dataclass
class OutraMaquina:
    maquina: str
    desde: str
    batida: str


class Trava:
    """Impede abrir o mesmo banco em duas máquinas. A batida é renovada a cada minuto;
    o prazo para outra máquina é longo porque o sincronizador demora a propagar."""

    PRAZO_MESMA_MAQUINA = dt.timedelta(minutes=2)
    PRAZO_OUTRA_MAQUINA = dt.timedelta(minutes=10)

    def __init__(self, pasta: Path, nome_maquina: str | None = None):
        self.arquivo = pasta / NOME_TRAVA
        self.maquina = nome_maquina or maquina()
        self.desde = agora().isoformat()
        self.minha = False

    def ocupada_por(self) -> OutraMaquina | None:
        dados = _ler_json(self.arquivo)
        if not dados or dados.get("desde") == self.desde:
            return None
        try:
            batida = dt.datetime.fromisoformat(dados["batida"])
        except (KeyError, ValueError):
            return None
        prazo = (self.PRAZO_MESMA_MAQUINA if dados.get("maquina") == self.maquina
                 else self.PRAZO_OUTRA_MAQUINA)
        if agora() - batida > prazo:
            return None  # abandonada (travou, desligou sem fechar)
        return OutraMaquina(dados.get("maquina", "?"), dados.get("desde", ""), dados["batida"])

    def adquirir(self, forcar: bool = False) -> OutraMaquina | None:
        outra = None if forcar else self.ocupada_por()
        if outra:
            return outra
        self.minha = True
        self.bater()
        return None

    def bater(self) -> None:
        if self.minha:
            _gravar_json(self.arquivo, {"maquina": self.maquina, "desde": self.desde,
                                        "batida": agora().isoformat()})

    def liberar(self) -> None:
        if self.minha and _ler_json(self.arquivo).get("desde") == self.desde:
            self.arquivo.unlink(missing_ok=True)
        self.minha = False


# --- Sincronização por pasta ------------------------------------------------


def copiar_banco(origem: Path, destino: Path) -> None:
    """Cópia consistente pela API de backup do SQLite, trocada de uma vez."""
    tmp = destino.with_name(f".{destino.name}.tmp")
    tmp.unlink(missing_ok=True)
    fonte = sqlite3.connect(origem)
    try:
        alvo = sqlite3.connect(tmp)
        try:
            fonte.backup(alvo)
        finally:
            alvo.close()
    finally:
        fonte.close()
    os.replace(tmp, destino)


class Sincronizador:
    """O banco de trabalho é local; a pasta sincronizada recebe cópias inteiras.
    `estado.json` (na pasta) e `local.json` (aqui) guardam a geração de cada lado."""

    def __init__(self, local: Path, pasta: Path, nome_maquina: str | None = None):
        self.banco_local = local / "trabalho.db"
        self.arquivo_local = local / "local.json"
        self.pasta = pasta
        self.maquina = nome_maquina or maquina()
        self.trava_escrita = threading.Lock()
        self.avisos: list[str] = []
        self.ultimo_envio: str = ""

    @property
    def banco_remoto(self) -> Path:
        return self.pasta / NOME_BANCO

    def _local(self) -> dict:
        return {"geracao_base": 0, "alterado": False, **_ler_json(self.arquivo_local)}

    def _remoto(self) -> dict:
        return {"geracao": 0, **_ler_json(self.pasta / NOME_ESTADO)}

    def marcar_alterado(self) -> None:
        with self.trava_escrita:
            dados = self._local()
            if not dados["alterado"]:
                _gravar_json(self.arquivo_local, {**dados, "alterado": True})

    @property
    def ha_envio_pendente(self) -> bool:
        return self._local()["alterado"] or (
            self.banco_local.exists() and not self.banco_remoto.exists())

    def _guardar_conflito(self, origem: Path) -> Path:
        pasta = self.pasta / "conflitos"
        pasta.mkdir(exist_ok=True)
        nome = f"{self.maquina}-{agora():%Y-%m-%d-%H%M%S}.db"
        destino = pasta / nome
        copiar_banco(origem, destino)
        return destino

    def puxar(self) -> None:
        """Ao abrir, antes do Django tocar no banco: traz a cópia da pasta se for mais
        nova. Se os dois lados mudaram, a pasta vence e o local vai para conflitos/."""
        if not self.banco_remoto.exists():
            return
        local, remoto = self._local(), self._remoto()
        if self.banco_local.exists() and remoto["geracao"] <= local["geracao_base"]:
            return
        if self.banco_local.exists() and local["alterado"]:
            destino = self._guardar_conflito(self.banco_local)
            self.avisos.append(
                f"Este computador tinha mudanças não enviadas e a pasta sincronizada "
                f"também mudou. Ficou valendo a versão da pasta; a deste computador foi "
                f"guardada em {destino}.")
        copiar_banco(self.banco_remoto, self.banco_local)
        _gravar_json(self.arquivo_local, {"geracao_base": remoto["geracao"], "alterado": False})

    def enviar(self) -> bool:
        """Grava a cópia na pasta. Não sobrescreve se outra máquina enviou nesse meio-
        tempo (aberta com "abrir mesmo assim"): guarda a nossa em conflitos/."""
        if not self.banco_local.exists():
            return False
        with self.trava_escrita:
            local, remoto = self._local(), self._remoto()
            if remoto["geracao"] > local["geracao_base"] and self.banco_remoto.exists():
                destino = self._guardar_conflito(self.banco_local)
                self.avisos.append(
                    f"Outro computador salvou na pasta enquanto este estava aberto. "
                    f"As mudanças daqui foram guardadas em {destino} e não foram enviadas.")
                _gravar_json(self.arquivo_local, {**local, "alterado": False})
                return False
            geracao = max(remoto["geracao"], local["geracao_base"]) + 1
            copiar_banco(self.banco_local, self.banco_remoto)
            self.ultimo_envio = agora().isoformat()
            _gravar_json(self.pasta / NOME_ESTADO, {
                "geracao": geracao, "maquina": self.maquina, "salvo_em": self.ultimo_envio})
            _gravar_json(self.arquivo_local, {"geracao_base": geracao, "alterado": False})
            return True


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
    sincronizador: Sincronizador | None = None
    trava: Trava | None = None
    encerrar: object = None  # função chamada por "Encerrar"
    porta: int = 0  # a porta em uso (a preferida pode estar ocupada)
    avisos: list[str] = field(default_factory=list)
    ultimo_espelho: str = ""
    ultimo_backup: str = ""
    sujo_envio: bool = False
    sujo_espelho: bool = True
    ultima_mudanca: float = 0.0

    def marcar_mudanca(self) -> None:
        self.sujo_envio = self.sujo_espelho = True
        self.ultima_mudanca = time.monotonic()
        if self.sincronizador:
            self.sincronizador.marcar_alterado()


ESTADO: Estado | None = None


def trocar_pasta_sincronizada(estado: Estado) -> str:
    """Aplica a pasta escolhida em Configurações sem reabrir o app, quando é seguro.

    "ativa": a pasta não tem banco (primeiro computador); a sincronização começa já.
    "reabrir": a pasta já tem um banco, que precisa ser trazido antes de o Django abrir
    o local; vale ao reabrir. "ocupada": outro computador está com a trava.
    "desligada": a pasta foi apagada da configuração."""
    if estado.trava:
        estado.trava.liberar()
    estado.trava = estado.sincronizador = None
    if not estado.config.pasta_sincronizada:
        return "desligada"
    pasta = Path(estado.config.pasta_sincronizada)
    if (pasta / NOME_BANCO).exists():
        return "reabrir"
    trava = Trava(pasta)
    if trava.adquirir():
        return "ocupada"
    estado.trava = trava
    estado.sincronizador = Sincronizador(estado.local, pasta)
    estado.sujo_envio = True
    estado.ultima_mudanca = 0.0  # envia no próximo passo
    return "ativa"


class Tarefas(threading.Thread):
    """Em segundo plano: espelha, envia a cópia, bate a trava, faz o backup do dia."""

    ESPERA_ENVIO = 15  # segundos sem mudanças antes de enviar
    INTERVALO = 3

    def __init__(self, estado: Estado, usuario_id: int):
        super().__init__(name="academic-tracker-tarefas", daemon=True)
        self.estado = estado
        self.usuario_id = usuario_id
        self.parar_evento = threading.Event()
        self.ultima_batida = 0.0
        self.ultimo_dia_backup: dt.date | None = None

    def _usuario(self):
        from django.contrib.auth import get_user_model

        return get_user_model().objects.get(id=self.usuario_id)

    def passo(self, final: bool = False) -> None:
        from django.db import close_old_connections

        e = self.estado
        close_old_connections()
        try:
            if e.config.pasta_obsidian and e.sujo_espelho:
                e.sujo_espelho = False
                espelhar(self._usuario(), Path(e.config.pasta_obsidian))
                e.ultimo_espelho = agora().isoformat()
            s = e.sincronizador
            if s:
                pronto = time.monotonic() - e.ultima_mudanca >= self.ESPERA_ENVIO
                if (e.sujo_envio or s.ha_envio_pendente) and (pronto or final):
                    e.sujo_envio = False
                    s.enviar()
                    e.avisos.extend(a for a in s.avisos if a not in e.avisos)
                if e.trava and time.monotonic() - self.ultima_batida >= 60:
                    e.trava.bater()
                    self.ultima_batida = time.monotonic()
                hoje = dt.date.today()
                if self.ultimo_dia_backup != hoje:
                    backup_diario(self._usuario(), s.pasta, hoje)
                    self.ultimo_dia_backup = hoje
                    e.ultimo_backup = agora().isoformat()
        except Exception as erro:  # noqa: BLE001 - o laço não pode morrer por um erro de disco
            aviso = f"Falha na sincronização ou no espelho: {erro}"
            if aviso not in e.avisos:
                e.avisos.append(aviso)
        finally:
            close_old_connections()

    def run(self) -> None:
        while not self.parar_evento.wait(self.INTERVALO):
            self.passo()

    def parar(self) -> None:
        self.parar_evento.set()
        self.passo(final=True)
        if self.estado.trava:
            self.estado.trava.liberar()


def conectar_sinais() -> None:
    """Qualquer gravação nos modelos do app marca "há o que enviar e espelhar"."""
    from django.db.models.signals import m2m_changed, post_delete, post_save

    def ao_mudar(sender, **_):
        if ESTADO is not None and getattr(sender, "_meta", None) and \
                sender._meta.app_label in ("tracker", "auth"):
            ESTADO.marcar_mudanca()

    for sinal in (post_save, post_delete, m2m_changed):
        sinal.connect(ao_mudar, weak=False, dispatch_uid=f"desktop-{id(sinal)}")
