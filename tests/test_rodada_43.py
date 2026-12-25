"""Ajustes da avaliação de UX de 24/12/2026 (rodada 43, docs/ux/analise-2026-12.md)."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from tracker import estudo, servicos
from tracker.markdown import resumo
from tracker.models import MetaEstudo, Registro, Seguir


def test_resumo_separa_itens_de_lista_e_tarefas():
    texto = "**Ideia:** limiar.\n\n- [x] Ler métodos\n- [ ] Comparar"
    assert resumo(texto, 200) == "Ideia: limiar. · ✓ Ler métodos · Comparar"


def test_quem_mais_estuda_so_quando_ha_mais_alguem(client, logado, criar_usuario, settings):
    settings.RECURSOS = {**settings.RECURSOS, "social": True}
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Minha tese", tipo="tese")
    url = reverse("editar_registro", args=[r.id])
    assert "Quem mais estuda" not in client.get(url).content.decode()
    Registro.objects.create(usuario=criar_usuario("bia"), item=r.item)
    assert "Quem mais estuda" in client.get(url).content.decode()


def test_amigos_fica_verde_com_a_meta_da_semana(client, logado):
    ana = logado("ana")
    MetaEstudo.objects.create(usuario=ana, tipo="dias", valor=1)
    r, _ = servicos.adicionar(ana, "", titulo="Livro", tipo="livro")
    estudo.registrar_sessao(ana, r.id, 30)
    eu = estudo.amigos(ana)[0]
    assert eu.cumprida
    assert 'class="semana-amigo cumprida"' in client.get(reverse("feed")).content.decode()


def test_conta_nova_sem_numeros_zerados_no_inicio(client, logado):
    ana = logado("ana")
    assert "semanas seguidas" not in client.get(reverse("inicio")).content.decode()
    r, _ = servicos.adicionar(ana, "", titulo="Livro", tipo="livro")
    estudo.registrar_sessao(ana, r.id, 30)
    assert "nesta semana" in client.get(reverse("inicio")).content.decode()


def test_obra_em_producao_conta_tempo_de_trabalho(client, logado):
    ana = logado("ana")
    r, _ = servicos.adicionar(ana, "", titulo="Minha tese", tipo="tese")
    Registro.objects.filter(id=r.id).update(producao=True)
    estudo.registrar_sessao(ana, r.id, 30)
    html = client.get(reverse("meus_itens")).content.decode()
    assert "de trabalho" in html


def test_seguidor_nao_quebra_amigos(client, logado, criar_usuario):
    ana = logado("ana")
    bia = criar_usuario("bia")
    Seguir.objects.create(seguidor=ana, seguido=bia)
    linhas = estudo.amigos(ana, timezone.localdate() + timedelta(days=0))
    assert len(linhas) == 2 and not linhas[1].cumprida
