"""Termo de participação: página, aceite no primeiro acesso e encerramento da turma (ADR 0120)."""

import datetime as dt
import os
import time
from urllib.parse import urlencode

import pytest
from conftest import SENHA
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.urls import reverse
from django.utils import timezone

from tracker import senha, termo
from tracker.models import AceiteTermo

CAMPOS = {"disciplina": "Projeto e desenvolvimento de software", "inicio": "2027-02-02",
          "fim": "2027-03-20", "contato": "lambdageo@ufma.br"}


@pytest.fixture
def com_termo(settings):
    settings.RECURSOS = {**settings.RECURSOS, "termo": True}
    settings.TERMO = dict(CAMPOS)
    return settings


def _aceitar(client, **extra):
    return client.post(reverse("aceitar_termo"),
                       {"aceito": "on", "maior_idade": "on", **extra})


# --- Desligado ---------------------------------------------------------------------


def test_desligado_nao_muda_nada(client, logado):
    logado("ana")
    assert client.get(reverse("inicio")).status_code == 200
    assert client.get(reverse("termo")).status_code == 404
    assert "Termo de participação" not in client.get(reverse("conta")).content.decode()


# --- Página do termo -----------------------------------------------------------------


def test_pagina_aberta_para_visitante_com_os_campos(client, com_termo):
    html = client.get(reverse("termo")).content.decode()
    assert "Projeto e desenvolvimento de software" in html
    assert "02/02/2027" in html and "20/03/2027" in html
    assert "lambdageo@ufma.br" in html
    assert "a definir" not in html


def test_campo_vazio_aparece_como_a_definir(client, com_termo):
    com_termo.TERMO = {**CAMPOS, "disciplina": ""}
    html = client.get(reverse("termo")).content.decode()
    assert "[a definir: nome da disciplina]" in html


def test_rodape_leva_ao_termo(client, com_termo, logado):
    logado("ana")
    _aceitar(client)
    html = client.get(reverse("inicio")).content.decode()
    assert f'href="{reverse("termo")}"' in html and "mailto:lambdageo@ufma.br" in html
    rodape = html[html.index('class="rodape-termo"'):].split("</footer>")[0]
    assert "·" not in rodape


# --- Aceite ------------------------------------------------------------------------


def test_sem_aceite_qualquer_tela_leva_ao_termo(client, com_termo, logado):
    logado("ana")
    r = client.get(reverse("meus_itens"))
    assert r.status_code == 302
    assert r.url.startswith(reverse("aceitar_termo"))
    assert r.url.endswith("?" + urlencode({"proximo": reverse("meus_itens")}))


def test_aceitar_registra_versao_e_volta_para_onde_ia(client, com_termo, logado):
    ana = logado("ana")
    r = _aceitar(client, proximo=reverse("progresso"))
    assert r.url == reverse("progresso")
    aceite = AceiteTermo.objects.get(usuario=ana)
    assert aceite.versao == termo.versao_atual()
    assert aceite.aceito_em <= timezone.now()
    assert client.get(reverse("meus_itens")).status_code == 200


def test_precisa_marcar_as_duas_caixas(client, com_termo, logado):
    ana = logado("ana")
    r = client.post(reverse("aceitar_termo"), {"aceito": "on"})
    assert r.status_code == 200
    assert "maiores de 18" in r.content.decode()
    assert not AceiteTermo.objects.filter(usuario=ana).exists()


def test_proximo_de_fora_e_ignorado(client, com_termo, logado):
    logado("ana")
    r = _aceitar(client, proximo="https://outro.example/roubo")
    assert r.url == reverse("boas_vindas")  # conta sem itens; nunca o endereço de fora


def test_mudar_um_campo_pede_aceite_de_novo(client, com_termo, logado):
    ana = logado("ana")
    _aceitar(client)
    com_termo.TERMO = {**CAMPOS, "fim": "2027-03-27"}
    r = client.get(reverse("meus_itens"))
    assert r.url.startswith(reverse("aceitar_termo"))
    assert "O termo mudou" in client.get(r.url).content.decode()
    _aceitar(client)
    assert AceiteTermo.objects.filter(usuario=ana).count() == 2


# --- Texto próprio (AT_TERMO_ARQUIVO) ------------------------------------------------


def test_texto_do_app_nao_traz_quem_mantem(client, com_termo):
    html = client.get(reverse("termo")).content.decode()
    assert "O que é" in html
    assert "Sérgio" not in html and "UFMA" not in html and "LambdaGeo" not in html
    assert termo.versao_atual().startswith(f"{termo.VERSAO_TEXTO}-")


@pytest.fixture
def arquivo(com_termo, tmp_path):
    caminho = tmp_path / "termo.html"
    caminho.write_text(
        "<h3>Nosso termo</h3><p>Disciplina {{ t.disciplina }}, até {{ t.fim|date:'d/m/Y' }}."
        " <a href=\"{% url 'levar_dados' %}\">Leve</a> <b>&amp;</b></p>", encoding="utf-8")
    com_termo.TERMO_ARQUIVO = str(caminho)
    return caminho


def test_arquivo_troca_o_texto_e_usa_os_campos(client, arquivo, logado):
    html = client.get(reverse("termo")).content.decode()
    assert "Nosso termo" in html and "Projeto e desenvolvimento de software" in html
    assert "20/03/2027" in html and f'href="{reverse("levar_dados")}"' in html
    assert "<b>&amp;</b>" in html  # o HTML do arquivo não é escapado
    assert "O que é" not in html
    assert f"Versão {termo.rotulo_versao()}." in html
    logado("ana")
    assert "Nosso termo" in client.get(reverse("aceitar_termo")).content.decode()


def test_editar_o_arquivo_pede_aceite_de_novo(client, arquivo, logado):
    ana = logado("ana")
    _aceitar(client)
    assert client.get(reverse("meus_itens")).status_code == 200
    arquivo.write_text(arquivo.read_text(encoding="utf-8") + "<p>Mais uma regra.</p>",
                       encoding="utf-8")
    os.utime(arquivo, ns=(time.time_ns() + 10**9, time.time_ns() + 10**9))
    r = client.get(reverse("meus_itens"))
    assert r.url.startswith(reverse("aceitar_termo"))
    _aceitar(client)
    assert AceiteTermo.objects.filter(usuario=ana).count() == 2


def test_arquivo_que_nao_abre_aparece_na_conferencia(com_termo, tmp_path):
    com_termo.TERMO_ARQUIVO = str(tmp_path / "nao-existe.html")
    erros = termo.conferir_arquivo()
    assert [e.id for e in erros] == ["tracker.E001"]
    (tmp_path / "quebrado.html").write_text("{% if %}", encoding="utf-8")
    com_termo.TERMO_ARQUIVO = str(tmp_path / "quebrado.html")
    assert [e.id for e in termo.conferir_arquivo()] == ["tracker.E002"]


def test_sem_termo_ligado_o_arquivo_nao_e_conferido(settings, tmp_path):
    settings.TERMO_ARQUIVO = str(tmp_path / "nao-existe.html")
    assert termo.conferir_arquivo() == []


def test_sem_aceite_ainda_pode_sair_exportar_e_apagar(client, com_termo, logado):
    logado("ana")
    for nome in ("termo", "exportar", "apagar_conta"):
        assert client.get(reverse(nome)).status_code == 200, nome
    assert client.post(reverse("sair")).status_code == 302


def test_equipe_nao_precisa_aceitar(client, com_termo, django_user_model):
    chefe = django_user_model.objects.create_user("chefe", password=SENHA, is_staff=True)
    client.force_login(chefe)
    assert client.get(reverse("meus_itens")).status_code == 200


def test_primeiro_acesso_pelo_link_cai_no_termo(client, com_termo, criar_usuario):
    ana = criar_usuario("ana")
    client.post(reverse("nova_senha"), {"codigo": senha.codigo_para(ana)})
    r = client.post(reverse("nova_senha"), {"senha": "outra-Senha-forte-42"})
    assert r.url == reverse("boas_vindas")
    r = client.get(r.url)
    assert r.url.startswith(reverse("aceitar_termo"))
    html = client.get(r.url).content.decode()
    assert "Li e aceito o termo de participação." in html
    assert "Tenho 18 anos ou mais." in html
    # depois do aceite, as quatro perguntas de boas-vindas (revisão antes de congelar)
    r = client.post(r.url, {"aceito": "on", "maior_idade": "on", "proximo": "/boas-vindas/"})
    assert r.url == reverse("boas_vindas")
    assert "Boas-vindas" in client.get(r.url).content.decode()


def test_aceite_sem_destino_leva_a_boas_vindas_so_sem_itens(client, com_termo, logado):
    from tracker.models import Item, Registro, Status
    ana = logado("ana")
    assert _aceitar(client).url == reverse("boas_vindas")
    item = Item.objects.create(titulo="Um livro", criado_por=ana)
    Registro.objects.create(usuario=ana, item=item, status=Status.ESTUDANDO)
    assert termo.proximo_do_aceite(ana, "") == "inicio"
    assert termo.proximo_do_aceite(ana, "/meus/") == "/meus/"


def test_conta_mostra_data_do_aceite(client, com_termo, logado):
    logado("ana")
    _aceitar(client)
    html = client.get(reverse("conta")).content.decode()
    assert "Você aceitou o termo em" in html


# --- Aviso de encerramento -------------------------------------------------------------


def test_aviso_aparece_uma_semana_antes_do_fim(client, com_termo, logado):
    hoje = timezone.localdate()
    com_termo.TERMO = {**CAMPOS, "fim": (hoje + dt.timedelta(days=10)).isoformat()}
    logado("ana")
    _aceitar(client)
    assert "serão apagadas" not in client.get(reverse("inicio")).content.decode()
    com_termo.TERMO = {**CAMPOS, "fim": (hoje + dt.timedelta(days=7)).isoformat()}
    _aceitar(client)
    assert "serão apagadas" in client.get(reverse("inicio")).content.decode()


# --- Encerramento da turma --------------------------------------------------------------


def test_encerrar_turma_so_lista_sem_apagar(com_termo, criar_usuario, capsys):
    criar_usuario("ana")
    call_command("encerrar_turma")
    assert "ana" in capsys.readouterr().out
    assert get_user_model().objects.filter(username="ana").exists()


def test_encerrar_turma_recusa_antes_do_fim(com_termo, criar_usuario):
    criar_usuario("ana")
    com_termo.TERMO = {**CAMPOS, "fim": timezone.localdate().isoformat()}
    with pytest.raises(CommandError, match="Ainda não"):
        call_command("encerrar_turma", "--apagar", "--sem-perguntar")


def test_encerrar_turma_apaga_alunos_e_poupa_equipe(com_termo, criar_usuario, django_user_model):
    criar_usuario("ana")
    criar_usuario("bia")
    django_user_model.objects.create_user("chefe", password=SENHA, is_staff=True)
    ontem = timezone.localdate() - dt.timedelta(days=1)
    com_termo.TERMO = {**CAMPOS, "fim": ontem.isoformat()}
    call_command("encerrar_turma", "--apagar", "--sem-perguntar", "--manter", "bia")
    nomes = set(django_user_model.objects.values_list("username", flat=True))
    assert nomes == {"bia", "chefe"}
