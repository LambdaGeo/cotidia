"""Configuração do Django. Tudo que muda entre máquinas vem de variáveis de ambiente."""

import ipaddress
import os
import re
from pathlib import Path

from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent

# Modo de execução (ADR 0022): "web" (Docker, servidor) ou "desktop" (definido pelo
# lançador em desktop/). O código consulta RECURSOS, nunca o modo diretamente.
MODO = os.environ.get("AT_MODO", "web")
if MODO not in ("web", "desktop"):
    raise RuntimeError(f"AT_MODO desconhecido: {MODO!r} (use web ou desktop)")
_DESKTOP = MODO == "desktop"
# AT_CADASTRO=0 fecha o cadastro de contas novas (servidor só para você ou um grupo).
_CADASTRO = os.environ.get("AT_CADASTRO", "1") == "1"
# AT_SOCIAL=0 desliga feed, perfis e seguir num servidor de uso pessoal.
_SOCIAL = os.environ.get("AT_SOCIAL", "1") == "1"
RECURSOS = {
    "social": not _DESKTOP and _SOCIAL,  # feed, pessoas, perfil público, seguir
    "cadastro": not _DESKTOP and _CADASTRO,  # criar conta
    "login": not _DESKTOP,     # telas de entrar e sair
    "desktop": _DESKTOP,       # acesso local, configurações, sincronização, espelho
}
# Avisos do cronômetro por Web Push (ADR 0093). Sem as chaves VAPID, ficam desligados.
# Gere com: python manage.py gerar_vapid
VAPID_PUBLICA = os.environ.get("AT_VAPID_PUBLICA", "")
VAPID_PRIVADA = os.environ.get("AT_VAPID_PRIVADA", "")
VAPID_CONTATO = os.environ.get("AT_VAPID_CONTATO", "")  # mailto:voce@exemplo.org
RECURSOS["avisos"] = not _DESKTOP and bool(VAPID_PUBLICA and VAPID_PRIVADA and VAPID_CONTATO)
# Termo de participação (ADR 0120): AT_TERMO=1 pede o aceite antes de usar o app e mostra o
# termo em /termo. Pensado para o Cotidia como experimento de disciplina. Os campos abaixo entram
# no texto; vazios, aparecem como "[a definir]". Mudar qualquer um pede o aceite de novo.
RECURSOS["termo"] = not _DESKTOP and os.environ.get("AT_TERMO", "0") == "1"
# Vitrine do catálogo (ADR 0119 e 0122): páginas de item, autor, veículo e coleções públicas
# abertas a quem não entrou. AT_VITRINE=0 pede login nelas (servidor de turma).
RECURSOS["vitrine"] = os.environ.get("AT_VITRINE", "1") == "1"
TERMO = {
    "disciplina": os.environ.get("AT_TERMO_DISCIPLINA", "").strip(),
    "inicio": os.environ.get("AT_TERMO_INICIO", "").strip(),  # AAAA-MM-DD
    "fim": os.environ.get("AT_TERMO_FIM", "").strip(),  # AAAA-MM-DD; as contas são apagadas depois
    "contato": os.environ.get("AT_TERMO_CONTATO", "").strip(),
}
# Texto próprio do termo: caminho de um arquivo HTML no servidor (fragmento de template do
# Django, com {{ t.disciplina }}, {{ t.inicio }}, {{ t.fim }} e {{ t.contato }}). Vazio usa o
# texto que vem no app. A versão sai do conteúdo: mudar o arquivo pede o aceite de novo.
TERMO_ARQUIVO = os.environ.get("AT_TERMO_ARQUIVO", "").strip()
# Segredo da janela do app desktop, gerado pelo lançador a cada execução.
SEGREDO_JANELA = os.environ.get("AT_SEGREDO_JANELA", "")
if _DESKTOP and len(SEGREDO_JANELA) < 32:
    raise RuntimeError("o modo desktop precisa de AT_SEGREDO_JANELA (use o lançador)")

_CHAVE_DEV = "chave-de-desenvolvimento-troque-em-producao-" + "x" * 20
SECRET_KEY = os.environ.get("AT_CHAVE_SECRETA", _CHAVE_DEV)
DEBUG = os.environ.get("AT_DEBUG", "1") == "1"
_CHAVES_FRACAS = (_CHAVE_DEV, "troque-esta-chave")
if not DEBUG and (SECRET_KEY in _CHAVES_FRACAS or len(SECRET_KEY) < 32):
    raise RuntimeError(
        "defina uma AT_CHAVE_SECRETA própria, com 32+ caracteres (veja .env.exemplo)"
    )

ALLOWED_HOSTS = os.environ.get("AT_HOSTS", "127.0.0.1,localhost").split(",")
CSRF_TRUSTED_ORIGINS = [
    o for o in os.environ.get("AT_ORIGENS_CONFIAVEIS", "").split(",") if o
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "tracker",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Comprime as páginas (HTML de 150 KB vira 30 KB). O uvicorn e o "tailscale serve" não
    # comprimem; o Django já embaralha o tamanho contra o ataque BREACH (ADR 0097).
    "django.middleware.gzip.GZipMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    # Marca da conta nas páginas, para o service worker e a fila do uso sem rede (ADR 0133).
    "tracker.offline.MarcaConta",
]
if _DESKTOP:
    MIDDLEWARE.append("tracker.acesso_local.AcessoLocal")
else:
    # Logo depois do SecurityMiddleware: fora de AT_ADMIN_REDES, o admin nem chega a responder.
    MIDDLEWARE.insert(1, "tracker.admin_restrito.AdminRestrito")
    MIDDLEWARE.append("tracker.termo.ExigeTermo")

ROOT_URLCONF = "config.urls"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.csp",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "tracker.contexto.cronometro",
                "tracker.contexto.revisao",
                "tracker.contexto.recursos",
                "tracker.contexto.indicacoes",
                "tracker.contexto.termo",
            ],
        },
    },
]

# Banco (ADR 0095). Padrão: um arquivo SQLite em AT_BANCO, sem servidor nenhum (o app
# desktop e o Docker simples). Com AT_BANCO_URL=postgres://usuario:senha@host:5432/nome,
# o servidor usa PostgreSQL; AT_BANCO continua dizendo onde ficam a mídia e os backups.
_ARQUIVO_BANCO = Path(os.environ.get("AT_BANCO") or BASE_DIR / "academic_tracker.db")


def _banco(url: str) -> dict:
    if not url:
        return {"ENGINE": "django.db.backends.sqlite3", "NAME": _ARQUIVO_BANCO}
    from urllib.parse import unquote, urlsplit

    partes = urlsplit(url)
    if partes.scheme not in ("postgres", "postgresql"):
        raise RuntimeError(f"AT_BANCO_URL: esquema {partes.scheme!r} não suportado (use postgres://)")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(partes.path.lstrip("/")),
        "USER": unquote(partes.username or ""),
        "PASSWORD": unquote(partes.password or ""),
        "HOST": partes.hostname or "",
        "PORT": str(partes.port or ""),
    }


DATABASES = {"default": _banco(os.environ.get("AT_BANCO_URL", ""))}
POSTGRES = DATABASES["default"]["ENGINE"].endswith("postgresql")

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LOGIN_URL = "entrar"
# Limite de tentativas de login erradas, em memória (ADR 0098): por conta neste endereço,
# por conta em qualquer endereço e por endereço em qualquer conta.
LOGIN_TENTATIVAS = int(os.environ.get("AT_LOGIN_TENTATIVAS", "5"))
LOGIN_TENTATIVAS_CONTA = int(
    os.environ.get("AT_LOGIN_TENTATIVAS_CONTA", str(LOGIN_TENTATIVAS * 4)))
LOGIN_TENTATIVAS_IP = int(os.environ.get("AT_LOGIN_TENTATIVAS_IP", "50"))
LOGIN_BLOQUEIO_MINUTOS = int(os.environ.get("AT_LOGIN_BLOQUEIO_MINUTOS", "15"))
# Proxies cujo X-Forwarded-For vale como endereço do cliente (endereços ou redes). O
# padrão cobre o `tailscale serve` na mesma máquina, que chega ao container pela rede do
# Docker (172.16.0.0/12) ou pelo loopback.
PROXIES_CONFIAVEIS = os.environ.get(
    "AT_PROXIES_CONFIAVEIS", "127.0.0.0/8,::1,172.16.0.0/12").split(",")
# O /admin (ADR 0117). AT_ADMIN_CAMINHO troca o endereço (ex.: "gestao-7f3k"), para não ficar
# onde todo robô procura. AT_ADMIN_REDES limita de onde ele abre: fora dessas redes, 404.
# Com o Funnel ligado, use as redes do Tailscale (100.64.0.0/10,fd7a:115c:a1e0::/48): o
# admin abre de qualquer aparelho seu na tailnet e de mais nenhum lugar. Vazio: sem limite.
# O endereço de quem acessa vem do mesmo cálculo do limite de login (AT_PROXIES_CONFIAVEIS).
ADMIN_CAMINHO = os.environ.get("AT_ADMIN_CAMINHO", "admin").strip().strip("/") or "admin"
if not re.fullmatch(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*", ADMIN_CAMINHO):
    raise RuntimeError(f"AT_ADMIN_CAMINHO inválido: {ADMIN_CAMINHO!r} (use letras, números, - e _)")
ADMIN_REDES = [r.strip() for r in os.environ.get("AT_ADMIN_REDES", "").split(",") if r.strip()]
for _rede in ADMIN_REDES:
    try:
        ipaddress.ip_network(_rede, strict=False)
    except ValueError:
        raise RuntimeError(f"AT_ADMIN_REDES: rede inválida {_rede!r}") from None
# Validade do link de redefinição de senha que o administrador gera no /admin (ADR 0099).
# O Django guarda em segundos; aqui se configura em horas.
PASSWORD_RESET_TIMEOUT = int(os.environ.get("AT_LINK_SENHA_HORAS", "72")) * 3600
# Backup diário do banco (servidor). Vazio desliga; no Docker é /data/backups.
BACKUPS_DIR = os.environ.get("AT_BACKUPS", "")
BACKUPS_GUARDADOS = int(os.environ.get("AT_BACKUPS_GUARDADOS", "30"))
# Quanto dura o login (ADR 0123). O padrão do Django são 2 semanas; num servidor de turma, com
# computadores de laboratório, 12 horas evitam que o próximo aluno entre na conta de quem
# esqueceu de sair. Cada acesso não renova o prazo: depois dele, entra de novo.
SESSION_COOKIE_AGE = int(os.environ.get("AT_SESSAO_HORAS", "336")) * 3600
LOGIN_REDIRECT_URL = "inicio"
# Uso sem rede (ADR 0133): o service worker guarda uma cópia das páginas de leitura (Início,
# Biblioteca, Caderno, Revisar...) e mostra a cópia quando a rede falha. Num servidor de turma
# com computadores de laboratório, desligue (AT_OFFLINE=0): nada fica guardado no aparelho.
# A fila das respostas da revisão funciona dos dois jeitos.
OFFLINE_PAGINAS = os.environ.get("AT_OFFLINE", "1") == "1"
LOGOUT_REDIRECT_URL = "entrar"

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Fortaleza"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Imagens enviadas (capas, ADR 0044): ao lado do banco, para irem junto no volume /data.
MEDIA_ROOT = Path(os.environ.get("AT_MIDIA") or _ARQUIVO_BANCO.parent / "midia")
MEDIA_URL = "/midia/"  # não é servido direto: cada imagem passa por uma view que confere o dono
# No desktop não há collectstatic: o WhiteNoise acha os arquivos nos apps.
WHITENOISE_USE_FINDERS = DEBUG or _DESKTOP
# No servidor (imagem Docker), os estáticos ganham o hash do conteúdo no nome e versões
# comprimidas: o navegador guarda o CSS por um ano e só baixa de novo quando ele muda
# (ADR 0097). Liga quando o collectstatic roda com AT_ESTATICOS_COM_HASH=1 ou quando o
# manifesto que ele gera já existe; sem ele (desenvolvimento, testes, desktop), nomes simples.
if not _DESKTOP and (os.environ.get("AT_ESTATICOS_COM_HASH") == "1"
                     or (STATIC_ROOT / "staticfiles.json").exists()):
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Envio de arquivos (avaliação de segurança de 25/12/2026): o handler do Cotidia corta o envio
# que passa de AT_ENVIO_MAXIMO_MB antes de ele ir inteiro para o disco. A importação aceita
# até 5 MB; o resto é folga para o cabeçalho do formulário.
ENVIO_MAXIMO_MB = int(os.environ.get("AT_ENVIO_MAXIMO_MB", "10"))
FILE_UPLOAD_HANDLERS = [
    "tracker.envios.LimiteDeEnvio",
    "django.core.files.uploadhandler.MemoryFileUploadHandler",
    "django.core.files.uploadhandler.TemporaryFileUploadHandler",
]

# Cookies só via HTTPS. Ligado por padrão em produção; desligue (AT_HTTPS=0) para
# testar sem DEBUG num endereço http, como o docker compose local.
_HTTPS = os.environ.get("AT_HTTPS", "0" if DEBUG else "1") == "1"
if _HTTPS:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
# Content-Security-Policy (ADR 0117): o navegador só roda os scripts da própria página que
# levam o nonce sorteado a cada resposta ({% csp_nonce_attr %} nos templates). Um texto
# injetado com <script> ou onclick="..." não roda, mesmo que escape do filtro do Markdown.
# Estilos inline continuam permitidos (o app usa style="..." em muitos lugares). Tudo vem do
# próprio endereço: capas, ícones e o service worker. AT_CSP=relatorio só avisa no console do
# navegador, sem bloquear (para investigar se algo parar); AT_CSP=0 desliga. No app desktop
# fica desligada por padrão: a janela é só sua e o pywebview conversa com a página.
_CSP = os.environ.get("AT_CSP", "0" if _DESKTOP else "1")
if _CSP not in ("1", "0", "relatorio"):
    raise RuntimeError(f"AT_CSP desconhecido: {_CSP!r} (use 1, relatorio ou 0)")
_POLITICA = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.NONCE],
    "style-src": [CSP.SELF, CSP.UNSAFE_INLINE],
    "img-src": [CSP.SELF, "data:", "blob:"],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.SELF],
    "form-action": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
}
SECURE_CSP = _POLITICA if _CSP == "1" else {}
SECURE_CSP_REPORT_ONLY = _POLITICA if _CSP == "relatorio" else {}
# HSTS e redirecionamento para HTTPS, para um endereço público (roteiro de segurança e LGPD).
# Desligados por padrão: o `tailscale serve` já só fala HTTPS, e um HSTS ligado por engano
# prende o navegador ao HTTPS daquele domínio pelo tempo configurado. Comece com 3600 e
# suba para 31536000 quando tudo estiver certo. O redirecionamento precisa de um proxy que
# mande X-Forwarded-Proto: https (com AT_HTTPS=1); sem ele, as páginas entram em laço.
SECURE_HSTS_SECONDS = int(os.environ.get("AT_HSTS_SEGUNDOS", "0"))
SECURE_SSL_REDIRECT = os.environ.get("AT_REDIRECIONAR_HTTPS", "0") == "1"
if SECURE_SSL_REDIRECT and not _HTTPS:
    raise RuntimeError("AT_REDIRECIONAR_HTTPS=1 pede AT_HTTPS=1 (o proxy avisa que é HTTPS)")
