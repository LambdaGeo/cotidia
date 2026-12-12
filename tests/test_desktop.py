"""Modo desktop (ADR 0022) e sincronização pessoal (ADR 0023)."""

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


# --- Trava -------------------------------------------------------------------


def test_trava_entre_maquinas(tmp_path):
    casa = desktop.Trava(tmp_path, "casa")
    assert casa.adquirir() is None
    ufma = desktop.Trava(tmp_path, "ufma")
    outra = ufma.adquirir()
    assert outra and outra.maquina == "casa"
    assert ufma.adquirir(forcar=True) is None  # "abrir mesmo assim"
    casa.liberar()  # a trava já não é da casa: não apaga a da UFMA
    assert (tmp_path / desktop.NOME_TRAVA).exists()
    ufma.liberar()
    assert not (tmp_path / desktop.NOME_TRAVA).exists()


def test_trava_abandonada_expira(tmp_path, monkeypatch):
    desktop.Trava(tmp_path, "casa").adquirir()
    depois = desktop.agora() + dt.timedelta(minutes=11)
    monkeypatch.setattr(desktop, "agora", lambda: depois)
    assert desktop.Trava(tmp_path, "ufma").adquirir() is None


# --- Sincronização por pasta ---------------------------------------------------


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


@pytest.fixture
def duas_maquinas(tmp_path):
    drive = tmp_path / "drive"
    casa, ufma = tmp_path / "casa", tmp_path / "ufma"
    for p in (drive, casa, ufma):
        p.mkdir()
    return drive, desktop.Sincronizador(casa, drive, "casa"), desktop.Sincronizador(
        ufma, drive, "ufma")


def test_enviar_e_puxar(duas_maquinas):
    drive, casa, ufma = duas_maquinas
    _banco(casa.banco_local, "da casa")
    assert casa.ha_envio_pendente  # a pasta ainda não tem cópia
    assert casa.enviar()
    ufma.puxar()
    assert _valor(ufma.banco_local) == "da casa"
    _banco(ufma.banco_local, "da ufma")
    ufma.marcar_alterado()
    assert ufma.enviar()
    casa.puxar()
    assert _valor(casa.banco_local) == "da ufma"
    assert not (drive / "conflitos").exists()


def test_conflito_ao_abrir_guarda_a_versao_local(duas_maquinas):
    drive, casa, ufma = duas_maquinas
    _banco(casa.banco_local, "v1")
    casa.enviar()
    ufma.puxar()
    _banco(casa.banco_local, "casa offline")
    casa.marcar_alterado()  # mudou e não enviou (travou)
    _banco(ufma.banco_local, "ufma")
    ufma.marcar_alterado()
    ufma.enviar()
    casa.puxar()
    assert _valor(casa.banco_local) == "ufma"
    (conflito,) = (drive / "conflitos").glob("casa-*.db")
    assert _valor(conflito) == "casa offline" and casa.avisos


def test_nao_sobrescreve_envio_de_outra_maquina(duas_maquinas):
    drive, casa, ufma = duas_maquinas
    _banco(casa.banco_local, "v1")
    casa.enviar()
    ufma.puxar()
    _banco(ufma.banco_local, "ufma")
    ufma.marcar_alterado()
    ufma.enviar()
    _banco(casa.banco_local, "casa ao mesmo tempo")  # abriu "mesmo assim"
    casa.marcar_alterado()
    assert not casa.enviar()
    assert _valor(casa.banco_remoto) == "ufma"
    assert list((drive / "conflitos").glob("casa-*.db")) and casa.avisos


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


def test_tarefas_espelham_e_enviam(transactional_db, criar_usuario, tmp_path):
    # As tarefas rodam noutra thread, com outra conexão: os dados precisam estar gravados.
    # (No SQLite em memória dos testes a conexão é compartilhada; no PostgreSQL, não.)
    u = criar_usuario("ana")
    colecoes.criar_colecao(u, "Trilha")
    local, drive, cofre = tmp_path / "local", tmp_path / "drive", tmp_path / "cofre"
    for p in (local, drive, cofre):
        p.mkdir()
    _banco(local / "trabalho.db", "dados")
    estado = desktop.Estado(local=local, config=desktop.Config(
        pasta_sincronizada=str(drive), pasta_obsidian=str(cofre)))
    estado.sincronizador = desktop.Sincronizador(local, drive)
    estado.trava = desktop.Trava(drive)
    estado.trava.adquirir()
    tarefas = desktop.Tarefas(estado, u.id)
    tarefas.parar()  # passo final: espelha, envia, faz o backup e libera a trava
    assert (cofre / desktop.PASTA_ESPELHO / "Trilha.md").exists()
    assert _valor(drive / desktop.NOME_BANCO) == "dados"
    assert list((drive / "backups").glob("*.json"))
    assert not (drive / desktop.NOME_TRAVA).exists() and not estado.avisos


def test_sinais_marcam_mudanca(criar_usuario, tmp_path):
    desktop.conectar_sinais()
    estado = desktop.Estado(local=tmp_path, config=desktop.Config(), sujo_espelho=False)
    desktop.ESTADO = estado
    try:
        u = criar_usuario("ana")
        colecoes.criar_colecao(u, "Nova")
        assert estado.sujo_espelho and estado.sujo_envio
    finally:
        desktop.ESTADO = None


# --- Configurações --------------------------------------------------------------


@modo_desktop
def test_pagina_de_configuracoes(client, db, tmp_path, monkeypatch):
    monkeypatch.setattr(desktop, "ESTADO", desktop.Estado(local=tmp_path, config=desktop.Config()))
    client.get("/desktop/entrar/", {"s": SEGREDO})
    url = reverse("desktop_configuracoes")
    r = client.post(url, {"pasta_sincronizada": "relativa", "pasta_obsidian": ""})
    assert "caminho completo" in r.content.decode()
    cofre = tmp_path / "cofre"
    cofre.mkdir()
    client.post(url, {"pasta_sincronizada": "", "pasta_obsidian": str(cofre)})
    assert desktop.Config.carregar(tmp_path).pasta_obsidian == str(cofre)
    assert "Situação" in client.get(url).content.decode()


def test_escolher_pasta_vazia_sincroniza_sem_reabrir(criar_usuario, tmp_path):
    u = criar_usuario("ana")
    local, drive = tmp_path / "local", tmp_path / "drive"
    local.mkdir(), drive.mkdir()
    _banco(local / "trabalho.db", "dados")
    estado = desktop.Estado(local=local, config=desktop.Config(pasta_sincronizada=str(drive)))
    assert desktop.trocar_pasta_sincronizada(estado) == "ativa"
    desktop.Tarefas(estado, u.id).passo()
    assert _valor(drive / desktop.NOME_BANCO) == "dados"
    assert (drive / desktop.NOME_TRAVA).exists()
    outro = tmp_path / "outro"
    outro.mkdir()
    (outro / desktop.NOME_BANCO).write_bytes((drive / desktop.NOME_BANCO).read_bytes())
    estado.config.pasta_sincronizada = str(outro)
    assert desktop.trocar_pasta_sincronizada(estado) == "reabrir"  # tem dados: trazer ao abrir
    assert not (drive / desktop.NOME_TRAVA).exists()  # largou a trava da pasta anterior
    estado.config.pasta_sincronizada = ""
    assert desktop.trocar_pasta_sincronizada(estado) == "desligada"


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
