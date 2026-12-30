"""Modo desktop, recuperação legada e backup local."""

import datetime as dt
import sqlite3

import pytest
from django.conf import settings
from django.test import override_settings
from django.urls import reverse

from tracker import colecoes, desktop, servicos
from tracker.acesso_local import usuario_local

RECURSOS_DESKTOP = {"social": False, "cadastro": False, "login": False, "desktop": True}
SEGREDO = "s" * 40
modo_desktop = override_settings(
    RECURSOS=RECURSOS_DESKTOP, SEGREDO_JANELA=SEGREDO,
    MIDDLEWARE=[*settings.MIDDLEWARE, "tracker.acesso_local.AcessoLocal"])


# --- Recursos por modo --------------------------------------------------------


@modo_desktop
def test_desktop_esconde_social_cadastro_e_login(client, criar_usuario):
    u = criar_usuario("ana")
    client.force_login(u)
    for nome, args in (("feed", []), ("pessoas", []), ("perfil", ["ana"]), ("cadastro", []),
                       ("entrar", [])):
        assert client.get(reverse(nome, args=args)).status_code == 404, nome
    html = client.get(reverse("meus_itens")).content.decode()
    assert "<span>Amigos</span>" not in html and "Configurações" in html and "Encerrar" in html
    assert "seguir" not in [p.chave for p in servicos.proximos_passos(u)]
    assert client.get(reverse("anotacoes")).status_code == 200
    assert client.post(reverse("nova_anotacao"), {"texto": "Offline"}).status_code == 302
    assert u.anotacoes.get().texto == "Offline"


def test_web_continua_com_tudo(client, logado):
    logado("ana")
    html = client.get(reverse("meus_itens")).content.decode()
    assert "<span>Amigos</span>" in html and "Configurações" not in html
    assert client.get(reverse("desktop_configuracoes")).status_code == 404


# --- Acesso local com segredo ---------------------------------------------------


@modo_desktop
def test_sem_segredo_nao_entra(client, db):
    assert client.get("/meus/").status_code == 403
    assert client.get("/desktop/entrar/?s=errado").status_code == 403
    assert client.get("/desktop/entrar/").status_code == 403


@modo_desktop
def test_com_segredo_entra_como_dono_e_so_redireciona_para_dentro(client, db):
    r = client.get("/desktop/entrar/", {"s": SEGREDO, "proximo": "/colecoes/"})
    assert r.status_code == 302 and r["Location"] == "/colecoes/"
    assert client.get("/meus/").status_code == 200
    r = client.get("/desktop/entrar/", {"s": SEGREDO, "proximo": "//malicioso.example"})
    assert r["Location"] == "/"


def test_usuario_local_reaproveita_o_superusuario(criar_usuario):
    novo = usuario_local()
    assert novo.is_superuser and not novo.has_usable_password()
    assert usuario_local().id == novo.id


# --- Trava local e recuperação ------------------------------------------------


def test_trava_local(tmp_path):
    with desktop.TravaLocal(tmp_path):
        with pytest.raises(OSError), desktop.TravaLocal(tmp_path):
            pytest.fail("não deveria acessar os dados simultaneamente")
    with desktop.TravaLocal(tmp_path):
        assert (tmp_path / "cotidia-local.lock").exists()


def _banco(caminho, valor):
    con = sqlite3.connect(caminho)
    con.execute("create table if not exists t (v text)")
    con.execute("delete from t")
    con.execute("insert into t values (?)", (valor,))
    con.commit()
    con.close()


def _valor(caminho):
    con = sqlite3.connect(caminho)
    try:
        return con.execute("select v from t").fetchone()[0]
    finally:
        con.close()


def _banco_legado(caminho, valor):
    _banco(caminho, valor)
    con = sqlite3.connect(caminho)
    try:
        con.execute("create table django_migrations (id integer)")
        con.execute("create table auth_user (id integer)")
        con.commit()
    finally:
        con.close()


def test_recuperacao_explicita_preserva_ambos(tmp_path):
    local, drive = tmp_path / "local", tmp_path / "drive"
    local.mkdir(), drive.mkdir()
    banco = local / "trabalho.db"
    remoto = drive / desktop.NOME_BANCO
    _banco(banco, "local")
    _banco_legado(remoto, "legado")
    original = remoto.read_bytes()
    cfg = desktop.Config(pasta_sincronizada=str(drive))
    desktop.recuperar_pasta_antiga(local, cfg)
    assert _valor(banco) == "legado"
    (copia,) = (local / "recuperacao").glob("antes-*.db")
    assert _valor(copia) == "local"
    assert remoto.read_bytes() == original


def test_recuperacao_invalida_nao_substitui(tmp_path):
    local, drive = tmp_path / "local", tmp_path / "drive"
    local.mkdir(), drive.mkdir()
    banco = local / "trabalho.db"
    _banco(banco, "local")
    (drive / desktop.NOME_BANCO).write_bytes(b"arquivo invalido")
    with pytest.raises(sqlite3.Error):
        desktop.recuperar_pasta_antiga(local, desktop.Config(pasta_sincronizada=str(drive)))
    assert _valor(banco) == "local"


def test_recuperacao_recusa_trava_ativa(tmp_path):
    local, drive = tmp_path / "local", tmp_path / "drive"
    local.mkdir(), drive.mkdir()
    _banco_legado(drive / desktop.NOME_BANCO, "legado")
    desktop._gravar_json(drive / desktop.NOME_TRAVA, {"batida": desktop.agora().isoformat()})
    with pytest.raises(ValueError, match="feche"):
        desktop.recuperar_pasta_antiga(local, desktop.Config(pasta_sincronizada=str(drive)))
    assert not (local / "trabalho.db").exists()


# --- Backup e espelho ------------------------------------------------------------


def test_backup_diario_guarda_30(criar_usuario, tmp_path):
    u = criar_usuario("ana")
    hoje = dt.date(2026, 11, 28)
    assert desktop.backup_diario(u, tmp_path, hoje)
    assert desktop.backup_diario(u, tmp_path, hoje) is None  # um por dia
    for n in range(1, 40):
        desktop.backup_diario(u, tmp_path, hoje - dt.timedelta(days=n))
    arquivos = sorted((tmp_path / "backups").glob("*.json"))
    assert len(arquivos) == 30 and arquivos[-1].name == "academic-tracker-2026-11-28.json"


def test_espelho_no_obsidian(criar_usuario, tmp_path):
    u = criar_usuario("ana")
    c = colecoes.criar_colecao(u, "Web Semântica")
    r, _ = servicos.adicionar(u, "", titulo="RDF Primer")
    colecoes.adicionar_a_colecao(u, c.id, r.id)
    pasta = tmp_path / desktop.PASTA_ESPELHO
    pasta.mkdir()
    (pasta / "minha nota.md").write_text("# escrevi à mão", encoding="utf-8")
    assert desktop.espelhar(u, tmp_path) == 2
    texto = (pasta / "Web Semântica.md").read_text(encoding="utf-8")
    assert texto.startswith(desktop.MARCA_ESPELHO) and "- [ ] **RDF Primer**" in texto
    assert desktop.espelhar(u, tmp_path) == 0  # nada mudou: nada regravado
    colecoes.atualizar_colecao(u, c.id, nome="Web Semântica e SPARQL")
    desktop.espelhar(u, tmp_path)
    assert not (pasta / "Web Semântica.md").exists()  # o antigo, gerado pelo app, sai
    assert (pasta / "Web Semântica e SPARQL.md").exists()
    assert (pasta / "minha nota.md").exists()  # nota da pessoa nunca é apagada


def test_tarefas_backup_local_sem_sincronizar(transactional_db, criar_usuario, tmp_path):
    u = criar_usuario("ana")
    colecoes.criar_colecao(u, "Trilha")
    local, drive, cofre = tmp_path / "local", tmp_path / "drive", tmp_path / "cofre"
    for p in (local, drive, cofre):
        p.mkdir()
    _banco(local / "trabalho.db", "dados")
    _banco(drive / desktop.NOME_BANCO, "antigo")
    antes = {p.name: p.read_bytes() for p in drive.iterdir()}
    estado = desktop.Estado(local=local, config=desktop.Config(
        pasta_sincronizada=str(drive), pasta_obsidian=str(cofre)))
    desktop.Tarefas(estado, u.id).parar()
    assert (cofre / desktop.PASTA_ESPELHO / "Trilha.md").exists()
    assert list((local / "backups").glob("*.json"))
    (copia,) = (local / "backups").glob("*.db")
    assert _valor(copia) == "dados"
    assert {p.name: p.read_bytes() for p in drive.iterdir()} == antes
    assert not estado.avisos


def test_sinais_marcam_mudanca(criar_usuario, tmp_path):
    desktop.conectar_sinais()
    estado = desktop.Estado(local=tmp_path, config=desktop.Config(), sujo_espelho=False)
    desktop.ESTADO = estado
    try:
        u = criar_usuario("ana")
        colecoes.criar_colecao(u, "Nova")
        assert estado.sujo_espelho
    finally:
        desktop.ESTADO = None


# --- Configurações --------------------------------------------------------------


@modo_desktop
def test_pagina_de_configuracoes(client, db, tmp_path, monkeypatch):
    monkeypatch.setattr(desktop, "ESTADO", desktop.Estado(local=tmp_path, config=desktop.Config()))
    client.get("/desktop/entrar/", {"s": SEGREDO})
    url = reverse("desktop_configuracoes")
    r = client.post(url, {"pasta_obsidian": "relativa"})
    assert "caminho completo" in r.content.decode()
    cofre = tmp_path / "cofre"
    cofre.mkdir()
    client.post(url, {"pasta_sincronizada": str(tmp_path), "pasta_obsidian": str(cofre)})
    cfg = desktop.Config.carregar(tmp_path)
    assert cfg.pasta_obsidian == str(cofre)
    assert not cfg.pasta_sincronizada
    assert "Situação" in client.get(url).content.decode()


def test_espelho_antigo_sai_e_notas_ficam(criar_usuario, tmp_path):
    """A pasta do espelho passou a se chamar Cotidia (ADR 0113): o que o app gerou na
    pasta antiga sai; uma nota da pessoa fica, e a pasta com ela."""
    u = criar_usuario("ana")
    colecoes.criar_colecao(u, "Trilha")
    antiga = tmp_path / desktop.PASTA_ESPELHO_ANTIGA
    antiga.mkdir()
    (antiga / "Trilha.md").write_text(desktop.MARCAS_ANTIGAS[0] + "\n\nvelho", encoding="utf-8")
    (antiga / "minha nota.md").write_text("# escrevi à mão", encoding="utf-8")
    desktop.espelhar(u, tmp_path)
    assert (tmp_path / "Cotidia" / "Trilha.md").exists()
    assert not (antiga / "Trilha.md").exists()
    assert (antiga / "minha nota.md").exists()
    (antiga / "minha nota.md").unlink()
    (antiga / "outra.md").write_text(desktop.MARCA_ESPELHO + "\n", encoding="utf-8")
    desktop.espelhar(u, tmp_path)
    assert not antiga.exists()  # vazia, a pasta antiga some
