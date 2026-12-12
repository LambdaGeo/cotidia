"""HSTS, redirecionamento para HTTPS e DEBUG desligado pelo uvicorn (roteiro de segurança).

Cada caso sobe a configuração num processo novo, porque ela é lida das variáveis de ambiente
uma vez só, na importação."""

import os
import subprocess  # nosec B404 - roda o próprio Python com argumentos fixos
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CHAVE = "c" * 40
LER = ("from django.conf import settings; "
       "print(settings.DEBUG, settings.SECURE_HSTS_SECONDS, settings.SECURE_SSL_REDIRECT)")


def _rodar(codigo: str, **vars_) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("AT_")}
    env.update({"DJANGO_SETTINGS_MODULE": "config.settings", **vars_})
    return subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=env,  # noqa: S603
                          capture_output=True, text=True, timeout=60)


def test_padrao_sem_hsts_nem_redirecionamento():
    r = _rodar("import django; django.setup(); " + LER, AT_DEBUG="1")
    assert r.stdout.split() == ["True", "0", "False"], r.stderr


def test_hsts_e_redirecionamento_por_variavel():
    r = _rodar("import django; django.setup(); " + LER, AT_DEBUG="0", AT_CHAVE_SECRETA=CHAVE,
               AT_HTTPS="1", AT_HSTS_SEGUNDOS="3600", AT_REDIRECIONAR_HTTPS="1")
    assert r.stdout.split() == ["False", "3600", "True"], r.stderr


def test_redirecionar_sem_https_e_recusado():
    r = _rodar("import django; django.setup()", AT_DEBUG="0", AT_CHAVE_SECRETA=CHAVE,
               AT_HTTPS="0", AT_REDIRECIONAR_HTTPS="1")
    assert r.returncode != 0 and "AT_REDIRECIONAR_HTTPS=1 pede AT_HTTPS=1" in r.stderr


def test_uvicorn_sem_configurar_nada_fica_sem_debug():
    r = _rodar("import config.asgi; " + LER, AT_CHAVE_SECRETA=CHAVE)
    assert r.stdout.split()[0] == "False", r.stderr


def test_uvicorn_sem_configurar_recusa_a_chave_de_desenvolvimento():
    r = _rodar("import config.asgi")
    assert r.returncode != 0 and "AT_CHAVE_SECRETA" in r.stderr


def test_uvicorn_com_debug_pedido():
    r = _rodar("import config.asgi; " + LER, AT_DEBUG="1")
    assert r.stdout.split()[0] == "True", r.stderr


def test_checagem_de_saude_do_docker_manda_o_cabecalho_https():
    dockerfile = (RAIZ / "Dockerfile").read_text()
    assert "'X-Forwarded-Proto': 'https'" in dockerfile


def test_imagem_docker_sai_sem_depuracao_e_com_versoes_fixadas():
    dockerfile = (RAIZ / "Dockerfile").read_text()
    assert "AT_DEBUG=0" in dockerfile
    assert "--require-hashes -r requirements.txt" in dockerfile
    assert "pip install --no-deps ." in dockerfile
