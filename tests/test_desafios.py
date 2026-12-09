"""Desafio da semana em dupla (ADR 0078)."""

from datetime import date, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from tracker import desafios, estudo, servicos
from tracker.estudo import inicio_da_semana
from tracker.models import Desafio


@pytest.fixture
def dupla(criar_usuario):
    ana, bia = criar_usuario("ana"), criar_usuario("bia")
    servicos.seguir(ana, "bia")
    servicos.seguir(bia, "ana")
    return ana, bia


def _estudar(u, dias):
    r, _ = servicos.adicionar(u, "", titulo=f"Livro de {u.username}", tipo="livro")
    for d in dias:
        estudo.registrar_sessao(u, r.id, 20, d)


def test_so_entre_amigos_mutuos_e_um_por_dupla(dupla, criar_usuario):
    ana, bia = dupla
    caio = criar_usuario("caio")
    servicos.seguir(ana, "caio")  # só um sentido
    with pytest.raises(servicos.Invalido):
        desafios.propor(ana, "caio", 5)
    with pytest.raises(servicos.Invalido):
        desafios.propor(ana, "bia", 2)  # meta fora de 3..7
    desafios.propor(ana, "bia", 5)
    with pytest.raises(servicos.Invalido):
        desafios.propor(bia, "ana", 4)  # já existe um entre as duas
    assert caio is not None


def test_comeca_nesta_semana_se_ainda_da_senao_na_proxima():
    segunda = date(2026, 12, 7)
    assert desafios._inicio_possivel(5, segunda) == segunda
    sexta = segunda + timedelta(days=4)  # restam sex, sáb, dom
    assert desafios._inicio_possivel(3, sexta) == segunda
    assert desafios._inicio_possivel(5, sexta) == segunda + timedelta(days=7)


def test_andamento_cumprido_sequencia_e_impossivel(dupla):
    ana, bia = dupla
    hoje = timezone.localdate()
    seg = inicio_da_semana(hoje)
    d = desafios.propor(ana, "bia", 3)
    d.status, d.inicio = Desafio.Status.ATIVO, seg - timedelta(days=14)
    d.save()
    # duas semanas anteriores: as duas cumpriram 3 dias
    antes = [seg - timedelta(days=k) for k in (14, 13, 12, 7, 6, 5)]
    _estudar(ana, antes + [hoje])
    _estudar(bia, antes)
    a = desafios.andamentos(ana, hoje=hoje)[0]
    assert a.parceiro == bia and a.sequencia == 2 and a.semana_passada is True
    assert a.meu_n == 1 and a.dele_n == 0 and a.eu_hoje and not a.parceiro_hoje
    assert not a.cumprido
    # impossível quando não restam dias suficientes para alguém
    domingo = seg + timedelta(days=6)
    if hoje == domingo:
        assert a.impossivel


def test_aceitar_recusar_encerrar_e_cartoes(client, dupla, logado):
    ana, bia = dupla
    d = desafios.propor(ana, "bia", 3)
    client.force_login(bia)
    feed = client.get(reverse("feed")).content.decode()
    assert "chamou você para um desafio" in feed
    assert f'href="{reverse("perfil", args=["ana"])}">' in feed  # nome leva ao perfil
    assert "chamou você para um desafio" in client.get(reverse("inicio")).content.decode()
    client.post(reverse("responder_desafio", args=[d.id]), {"aceitar": "1"})
    d.refresh_from_db()
    assert d.status == Desafio.Status.ATIVO and d.inicio is not None
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "Desafio com" in html or "começa na segunda" in html
    if "desafio-linhas" in html:  # já em andamento: Você também leva ao perfil (ADR 0091)
        assert f'href="{reverse("perfil", args=["bia"])}" title="Ver o seu perfil">Você</a>' in html
    client.post(reverse("encerrar_desafio", args=[d.id]))
    d.refresh_from_db()
    assert d.status == Desafio.Status.ENCERRADO
    # sem desafio e mútuos: o perfil oferece propor
    assert "Propor um desafio da semana" in client.get(
        reverse("perfil", args=["ana"])).content.decode()
    client.post(reverse("propor_desafio", args=["ana"]), {"dias": "4"})
    novo = Desafio.objects.get(status=Desafio.Status.PENDENTE)
    assert novo.proponente == bia and novo.dias == 4
    # quem não participa não mexe
    logado("caio")
    assert client.post(reverse("encerrar_desafio", args=[novo.id])).status_code == 404


def test_convite_pendente_expira_no_fim_da_semana(dupla):
    ana, bia = dupla
    d = desafios.propor(ana, "bia", 5)
    Desafio.objects.filter(id=d.id).update(
        criado_em=timezone.now() - timedelta(days=8))
    assert desafios.andamentos(bia) == []
    desafios.propor(bia, "ana", 4)  # o antigo não bloqueia mais


def test_desafio_por_item_conta_so_o_item_e_vira_lendo_juntos(client, dupla):
    """Adendo à ADR 0078: cada um escolhe um item; só as sessões dele contam; o mesmo item do
    catálogo vira "lendo juntos"; o progresso aparece em %."""
    ana, bia = dupla
    livro_a, _ = servicos.adicionar(ana, "", titulo="Livro Comum", tipo="livro",
                                    status="estudando")
    servicos.atualizar_registro(ana, livro_a.id, total=200, posicao=50, medida="paginas")
    outro_a, _ = servicos.adicionar(ana, "", titulo="Outro", tipo="livro", status="estudando")
    livro_b, _ = servicos.registrar_item(bia, livro_a.item_id, status="estudando")
    hoje = timezone.localdate()
    estudo.registrar_sessao(ana, outro_a.id, 30, hoje)  # não conta: outro item
    estudo.registrar_sessao(bia, livro_b.id, 30, hoje)

    d = desafios.propor(ana, "bia", 3, livro_a.id)
    assert d.escopo == Desafio.Escopo.ITEM
    with pytest.raises(servicos.Invalido):
        desafios.responder(bia, d.id, True)  # precisa escolher o item
    desafios.responder(bia, d.id, True, livro_b.id)
    d.refresh_from_db()
    Desafio.objects.filter(id=d.id).update(inicio=inicio_da_semana(hoje))
    a = desafios.andamentos(ana)[0]
    assert a.por_item and a.juntos and a.meu_n == 0 and a.dele_n == 1
    client.force_login(ana)
    perfil = client.get(reverse("perfil", args=["bia"])).content.decode()
    assert "Fazendo juntos com" in perfil and "25% · 50 de 200 páginas" in perfil
    inicio = client.get(reverse("inicio")).content.decode()
    assert "desafio-linha" in inicio and "Fazendo juntos" in inicio
    # item de outra pessoa não pode ser usado
    with pytest.raises(servicos.Invalido):
        desafios.propor(bia, "ana", 3, livro_a.id)


def test_desafio_por_tipo_conta_so_aquele_tipo(dupla):
    ana, bia = dupla
    curso, _ = servicos.adicionar(ana, "", titulo="Curso X", tipo="curso", status="estudando")
    livro, _ = servicos.adicionar(ana, "", titulo="Livro Y", tipo="livro", status="estudando")
    hoje = timezone.localdate()
    estudo.registrar_sessao(ana, livro.id, 30, hoje)  # livro não conta num desafio de cursos
    with pytest.raises(servicos.Invalido):
        desafios.propor(ana, "bia", 4, tipo="tese")  # fora da lista curta
    d = desafios.propor(ana, "bia", 4, tipo="curso")
    desafios.responder(bia, d.id, True)
    Desafio.objects.filter(id=d.id).update(inicio=inicio_da_semana(hoje))
    a = desafios.andamentos(ana)[0]
    assert a.rotulo_tipo == "cursos" and a.meu_n == 0
    estudo.registrar_sessao(ana, curso.id, 30, hoje)
    assert desafios.andamentos(ana)[0].meu_n == 1


def test_aceitar_adicionando_o_item_e_fazer_junto_pelo_item(client, dupla):
    ana, bia = dupla
    r, _ = servicos.adicionar(ana, "", titulo="Curso Z", tipo="curso", status="estudando")
    client.force_login(ana)
    pagina = client.get(reverse("fazer_junto", args=[r.id])).content.decode()
    assert "Fazer junto com um amigo" in pagina and 'value="bia"' in pagina
    client.post(reverse("fazer_junto", args=[r.id]), {"amigo": "bia", "dias": "4"})
    d = Desafio.objects.get()
    assert d.escopo == Desafio.Escopo.ITEM and d.registro_proponente_id == r.id
    client.force_login(bia)
    html = client.get(reverse("perfil", args=["ana"])).content.decode()
    assert "Adicionar à biblioteca e aceitar" in html
    client.post(reverse("responder_desafio", args=[d.id]), {"aceitar": "1", "adicionar": "1"})
    d.refresh_from_db()
    assert d.status == Desafio.Status.ATIVO
    assert d.registro_convidado.usuario == bia and d.registro_convidado.item_id == r.item_id
    assert d.registro_convidado.status == "estudando"


def test_sugestao_fazer_juntos_so_com_item_publico_do_amigo(client, dupla):
    ana, bia = dupla
    meu, _ = servicos.adicionar(ana, "", titulo="Livro Comum", tipo="livro", status="estudando")
    dela, _ = servicos.registrar_item(bia, meu.item_id, status="estudando")
    assert desafios.em_comum(ana, bia) == []  # o dela é privado
    servicos.atualizar_registro(bia, dela.id, visibilidade="publico")
    assert desafios.em_comum(ana, bia) == [meu]
    client.force_login(ana)
    html = client.get(reverse("perfil", args=["bia"])).content.decode()
    assert "Vocês dois estão em" in html and f'value="item:{meu.id}"' in html
