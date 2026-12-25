"""Revisão de usabilidade antes de congelar (25/12/2026): o + na barra do celular, conta nova
sem zeros em Amigos e Progresso, e "semanas seguidas" no lugar de "ofensiva"."""
import pytest
from django.urls import reverse
from django.utils import timezone

from tracker.models import Item, Registro, Sessao, Status


def test_mais_vai_para_a_barra_no_celular(client, logado):
    logado("ana")
    html = client.get(reverse("inicio")).content.decode()
    assert "fab-na-barra" in html and "fab-circulo" in html
    # sem um + da página, o da barra cria um item novo
    assert 'fab.href = "/meus/#novo"' in html
    assert "fab-oculto" not in html  # o + não some mais ao rolar


def _estudar(u):
    item = Item.objects.create(titulo="Um livro", criado_por=u)
    r = Registro.objects.create(usuario=u, item=item, status=Status.ESTUDANDO)
    Sessao.objects.create(usuario=u, registro=r, data=timezone.localdate(), minutos=30)


def test_conta_nova_sem_zeros_em_amigos_e_progresso(client, logado):
    ana = logado("ana")
    amigos = client.get(reverse("feed")).content.decode()
    assert "ofensiva-amigo" not in amigos and "ainda sem estudo" in amigos.lower()
    prog = client.get(reverse("progresso")).content.decode()
    assert "painel-ofensiva" not in prog
    assert "Sua constância aparece aqui depois do primeiro estudo" in prog
    assert "numeros-semana" not in prog
    _estudar(ana)
    assert "ofensiva-amigo" in client.get(reverse("feed")).content.decode()
    prog = client.get(reverse("progresso")).content.decode()
    assert "painel-ofensiva" in prog and "numeros-semana" in prog


@pytest.mark.parametrize("nome", ["boas_vindas", "progresso", "conta"])
def test_sem_ofensiva_no_texto(client, logado, nome):
    logado("ana")
    html = client.get(reverse(nome)).content.decode()
    texto = html.replace('class="painel-ofensiva', "").replace("ofensiva-amigo", "")
    assert "fensiva" not in texto.replace("painel-ofensiva", "")
