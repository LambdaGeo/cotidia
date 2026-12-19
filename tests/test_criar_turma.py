"""Comando criar_turma: contas da turma em lote, com o link de criar senha (ADR 0124)."""

import io

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.urls import reverse

from tracker import senha, turma

User = get_user_model()
BASE = "https://testserver"


def rodar(texto, *args, tmp_path=None, **kw):
    arquivo = tmp_path / "alunos.csv"
    arquivo.write_text(texto, encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    call_command("criar_turma", str(arquivo), "--endereco", BASE, *args,
                 stdout=out, stderr=err, **kw)
    return out.getvalue(), err.getvalue()


def links(saida):
    linhas = saida.strip().splitlines()[1:]
    return {u: (n, link) for u, n, link in (linha.split(";") for linha in linhas)}


@pytest.fixture
def hosts(settings):
    settings.ALLOWED_HOSTS = ["testserver"]


@pytest.mark.django_db
def test_cria_contas_sem_senha_e_links_que_funcionam(tmp_path, hosts):
    saida, resumo = rodar("usuario,nome\nana.silva,Ana Silva\nbruno_c,Bruno Costa\n",
                          tmp_path=tmp_path)
    gerados = links(saida)
    assert set(gerados) == {"ana.silva", "bruno_c"}
    ana = User.objects.get(username="ana.silva")
    assert ana.first_name == "Ana Silva"
    assert not ana.has_usable_password()
    assert not ana.email
    nome, link = gerados["ana.silva"]
    assert nome == "Ana Silva"
    assert link.startswith(BASE + reverse("nova_senha") + "#")
    assert senha.usuario_do_codigo(link.split("#", 1)[1]) == ana
    assert "2 conta(s) criadas, com links para https://testserver." in resumo
    assert "vence em 72 horas" in resumo


@pytest.mark.django_db
def test_link_do_comando_leva_a_criar_a_senha(client, tmp_path, hosts):
    saida, _ = rodar("ana.silva;Ana Silva\n", tmp_path=tmp_path)
    codigo = links(saida)["ana.silva"][1].split("#", 1)[1]
    client.post(reverse("nova_senha"), {"codigo": codigo})
    r = client.post(reverse("nova_senha"), {"senha": "Uma-senha-bem-forte-789"})
    assert r.status_code == 302
    assert User.objects.get(username="ana.silva").has_usable_password()
    client.logout()
    r = client.post(reverse("nova_senha"), {"codigo": codigo})
    assert r.status_code == 400  # o link vale uma vez


@pytest.mark.django_db
def test_aceita_ponto_e_virgula_tab_comentarios_e_nome_vazio(tmp_path, hosts):
    rodar("# turma 2027.1\n\nana;Ana\nbruno;\n", tmp_path=tmp_path)
    rodar("carla\tCarla Dias\n", tmp_path=tmp_path)
    assert set(User.objects.values_list("username", flat=True)) == {"ana", "bruno", "carla"}
    assert User.objects.get(username="carla").first_name == "Carla Dias"


@pytest.mark.django_db
def test_le_da_entrada_padrao(monkeypatch, hosts):
    monkeypatch.setattr("sys.stdin", io.StringIO("ana,Ana\n"))
    out = io.StringIO()
    call_command("criar_turma", "--endereco", BASE, stdout=out, stderr=io.StringIO())
    assert "ana;Ana;https://testserver/senha/nova/#" in out.getvalue()


@pytest.mark.django_db
def test_lista_com_erro_nao_cria_nada(tmp_path, hosts):
    with pytest.raises(CommandError) as erro:
        rodar("ana,Ana\nmaria jose,Maria\nANA,Ana de novo\n,Sem usuário\n", tmp_path=tmp_path)
    texto = str(erro.value)
    assert "linha 2" in texto and "linha 3" in texto and "linha 4" in texto
    assert not User.objects.exists()


@pytest.mark.django_db
def test_rodar_de_novo_nao_mexe_em_quem_ja_existe(tmp_path, hosts):
    rodar("ana,Ana\nbruno,Bruno\n", tmp_path=tmp_path)
    bruno = User.objects.get(username="bruno")
    bruno.set_password("Senha-que-o-bruno-criou-1")
    bruno.save()
    saida, resumo = rodar("Ana,Outro nome\nbruno,Bruno\ncarla,Carla\n", tmp_path=tmp_path)
    assert set(links(saida)) == {"carla"}
    assert User.objects.get(username="ana").first_name == "Ana"
    assert "ana (já existe; use --links-de-novo)" in resumo
    assert "bruno (já criou a senha)" in resumo
    saida, _ = rodar("ana,Ana\nbruno,Bruno\n", "--links-de-novo", tmp_path=tmp_path)
    assert set(links(saida)) == {"ana"}  # quem já criou a senha não ganha link
    assert User.objects.get(username="bruno").check_password("Senha-que-o-bruno-criou-1")


@pytest.mark.django_db
def test_equipe_nunca_recebe_link(tmp_path, hosts):
    User.objects.create_user("prof", is_staff=True)  # sem senha, mas é da equipe
    saida, resumo = rodar("prof,Professor\n", "--links-de-novo", tmp_path=tmp_path)
    assert saida == ""
    assert "prof (equipe)" in resumo


@pytest.mark.django_db
def test_simular_nao_cria_nem_gera_link(tmp_path, hosts):
    saida, resumo = rodar("ana,Ana\n", "--simular", tmp_path=tmp_path)
    assert saida == ""
    assert not User.objects.exists()
    assert "1 conta(s) seriam criadas" in resumo


@pytest.mark.django_db
@pytest.mark.parametrize("endereco, motivo", [
    ("testserver", "endereço completo"),
    ("https://outro.exemplo", "não está em AT_HOSTS"),
])
def test_endereco_errado_para_antes(tmp_path, hosts, endereco, motivo):
    arquivo = tmp_path / "alunos.csv"
    arquivo.write_text("ana,Ana\n")
    with pytest.raises(CommandError, match=motivo):
        call_command("criar_turma", str(arquivo), "--endereco", endereco,
                     stdout=io.StringIO(), stderr=io.StringIO())
    assert not User.objects.exists()


@pytest.mark.django_db
def test_sem_login_recusa(tmp_path, settings, hosts):
    settings.RECURSOS = {**settings.RECURSOS, "login": False}
    with pytest.raises(CommandError, match="desktop"):
        rodar("ana,Ana\n", tmp_path=tmp_path)


@pytest.mark.django_db
def test_sem_endereco_usa_o_de_at_hosts(tmp_path, settings):
    settings.ALLOWED_HOSTS = ["127.0.0.1", "localhost", "cotidia.exemplo"]
    settings.SESSION_COOKIE_SECURE = True  # AT_HTTPS=1
    arquivo = tmp_path / "alunos.csv"
    arquivo.write_text("ana,Ana\n")
    out = io.StringIO()
    call_command("criar_turma", str(arquivo), stdout=out, stderr=io.StringIO())
    assert "ana;Ana;https://cotidia.exemplo/senha/nova/#" in out.getvalue()


@pytest.mark.django_db
def test_sem_endereco_e_so_localhost_pede_o_endereco(tmp_path, settings):
    settings.ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
    arquivo = tmp_path / "alunos.csv"
    arquivo.write_text("ana,Ana\n")
    with pytest.raises(CommandError, match="diga o endereço"):
        call_command("criar_turma", str(arquivo), stdout=io.StringIO(), stderr=io.StringIO())
    assert not User.objects.exists()


# --- No manage.py shell ----------------------------------------------------------------


@pytest.fixture
def servidor(settings):
    settings.ALLOWED_HOSTS = ["localhost", "cotidia.exemplo"]
    settings.SESSION_COOKIE_SECURE = True


@pytest.mark.django_db
def test_aluno_no_shell_cria_e_devolve_o_link(servidor):
    link = turma.aluno("ana.silva", "Ana Silva")
    ana = User.objects.get(username="ana.silva")
    assert link.startswith("https://cotidia.exemplo/senha/nova/#")
    assert senha.usuario_do_codigo(link.split("#", 1)[1]) == ana
    assert ana.first_name == "Ana Silva" and not ana.has_usable_password()
    # De novo, antes de ela criar a senha: mesma conta, link que ainda funciona.
    assert senha.usuario_do_codigo(turma.aluno("ana.silva").split("#", 1)[1]) == ana
    assert User.objects.count() == 1


@pytest.mark.django_db
def test_aluno_no_shell_recusa_quem_ja_criou_a_senha_e_a_equipe(servidor):
    User.objects.create_user("bruno", password="Senha-do-bruno-forte-1")
    User.objects.create_user("prof", is_staff=True)
    with pytest.raises(turma.ErroDeTurma, match="já criou a senha"):
        turma.aluno("bruno")
    with pytest.raises(turma.ErroDeTurma, match="equipe"):
        turma.aluno("prof")
    with pytest.raises(turma.ErroDeTurma, match="só pode ter"):
        turma.aluno("maria jose", "Maria")


@pytest.mark.django_db
def test_turma_no_shell_aceita_texto_ou_lista(servidor, capsys):
    links_texto = turma.turma("ana,Ana Silva\nbruno,Bruno Costa\n")
    links_lista = turma.turma([("carla", "Carla Dias"), ("dora",)])
    assert [u for u, _, _ in links_texto] == ["ana", "bruno"]
    assert [u for u, _, _ in links_lista] == ["carla", "dora"]
    assert "carla;Carla Dias;https://cotidia.exemplo/senha/nova/#" in capsys.readouterr().out
