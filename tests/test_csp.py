"""Content-Security-Policy (ADR 0117): só roda script com o nonce da resposta."""

import re
from pathlib import Path

import pytest
from django.test import override_settings
from django.urls import reverse

from tracker import estudo, servicos
from tracker.models import Visibilidade

TEMPLATES = Path(__file__).resolve().parent.parent / "tracker" / "templates"
SCRIPT_INLINE = re.compile(r"<script(?![^>]*\bsrc=)([^>]*)>", re.IGNORECASE)
NONCE_NO_HTML = re.compile(r'nonce="([^"]+)"')


def test_templates_nao_tem_script_sem_nonce_nem_onclick():
    """Um <script> sem nonce ou um onclick="..." pararia de funcionar com a política."""
    problemas = []
    for arquivo in sorted(TEMPLATES.rglob("*.html")):
        texto = arquivo.read_text(encoding="utf-8")
        nome = arquivo.relative_to(TEMPLATES)
        for m in SCRIPT_INLINE.finditer(texto):
            if "csp_nonce_attr" not in m.group(1):
                problemas.append(f"{nome}: <script> sem {{% csp_nonce_attr %}}")
        for m in re.finditer(r"""\son[a-z]+\s*=\s*["']""", texto):
            problemas.append(f"{nome}: atributo de evento {m.group(0).strip()}")
        if re.search(r"""href=["']javascript:""", texto):
            problemas.append(f"{nome}: href javascript:")
    assert problemas == []


def _politica(resp):
    return resp.headers["Content-Security-Policy"]


def _nonce_do_cabecalho(resp):
    m = re.search(r"'nonce-([^']+)'", _politica(resp))
    assert m, _politica(resp)
    return m.group(1)


@pytest.fixture
def com_dados(criar_usuario, logado):
    criar_usuario("ana")
    eu = logado("eu")
    r, _ = servicos.adicionar(eu, "", titulo="Livro A", tipo="livro", status="estudando",
                              visibilidade=Visibilidade.PUBLICO)
    estudo.registrar_sessao(eu, r.id, 25)
    servicos.seguir(eu, "ana")
    return eu, r


def test_paginas_usam_o_nonce_do_cabecalho(client, com_dados):
    eu, r = com_dados
    urls = [reverse("inicio"), reverse("meus_itens"), reverse("editar_registro", args=[r.id]),
            reverse("progresso"), reverse("cartoes"),
            reverse("colecoes"), reverse("feed"), reverse("conta"),
            reverse("perfil", args=["eu"]), reverse("item", args=[r.item_id])]
    for url in urls:
        resp = client.get(url)
        assert resp.status_code == 200, url
        politica = _politica(resp)
        assert "script-src 'self' 'nonce-" in politica and "'unsafe-inline'" not in (
            politica.split("script-src")[1].split(";")[0]), url
        assert "object-src 'none'" in politica and "frame-ancestors 'none'" in politica
        nonce = _nonce_do_cabecalho(resp)
        html = resp.content.decode()
        scripts = SCRIPT_INLINE.findall(html)
        assert scripts, url
        for atributos in scripts:
            if 'type="application/json"' in atributos:
                continue  # dados (json_script), o navegador não executa
            assert f'nonce="{nonce}"' in atributos, (url, atributos)


def test_nonce_muda_a_cada_resposta(client, com_dados):
    a = _nonce_do_cabecalho(client.get(reverse("inicio")))
    b = _nonce_do_cabecalho(client.get(reverse("inicio")))
    assert a != b and len(a) >= 16


def test_pagina_sem_conexao_e_admin_tambem(client, django_user_model):
    resp = client.get(reverse("offline"))
    assert f'nonce="{_nonce_do_cabecalho(resp)}"' in resp.content.decode()
    chefe = django_user_model.objects.create_superuser("chefe", password="x" * 12)
    ana = django_user_model.objects.create_user("ana", password="x" * 12)
    client.force_login(chefe)
    # a tela do link de senha (ADR 0099) tem script próprio, para copiar o link
    resp = client.post(f"/admin/auth/user/{ana.pk}/link-senha/")
    assert resp.status_code == 200
    assert f'<script nonce="{_nonce_do_cabecalho(resp)}">' in resp.content.decode()
    assert "Content-Security-Policy" in client.get("/admin/").headers


def test_modo_relatorio_so_avisa(client, com_dados, settings):
    politica = settings.SECURE_CSP
    with override_settings(SECURE_CSP={}, SECURE_CSP_REPORT_ONLY=politica):
        resp = client.get(reverse("inicio"))
    assert "Content-Security-Policy" not in resp.headers
    assert "'nonce-" in resp.headers["Content-Security-Policy-Report-Only"]
