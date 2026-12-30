"""Varredura de autorização: Bob tenta todas as rotas com os ids dos objetos privados da Ana.

Complementa test_privacidade.py, que testa caso a caso. Aqui a lista de rotas vem do próprio
Django, então uma rota nova entra na varredura sem ninguém lembrar de escrever o teste: para
cada uma, GET e POST vazio como Bob, e nada do que é da Ana pode aparecer nem mudar.
Se uma rota nova pedir um parâmetro que a varredura não conhece, o teste falha e pede o id
em IDS (roteiro de segurança e LGPD, etapa de autorização).
"""

import datetime as dt
import re

import pytest
from conftest import SENHA
from django.urls import URLPattern, URLResolver, get_resolver

from tracker.models import (
    Anotacao,
    Cartao,
    Colecao,
    Consulta,
    Desafio,
    Entrada,
    Indicacao,
    Item,
    MetaAnual,
    MetaRecorte,
    Referencia,
    Registro,
    Secao,
    Sessao,
)

MARCA = b"SEGREDO"
PARAMETRO = re.compile(r"<(?:\w+:)?(\w+)>")


def _rotas(resolver, prefixo=""):
    for p in resolver.url_patterns:
        if isinstance(p, URLResolver):
            yield from _rotas(p, prefixo + str(p.pattern))
        elif isinstance(p, URLPattern):
            yield prefixo + str(p.pattern)


def _corpo(resposta) -> bytes:
    if getattr(resposta, "streaming", False):
        return b"".join(resposta.streaming_content)
    return resposta.content


@pytest.fixture
def dados_da_ana(criar_usuario):
    ana, bob, carlos = (criar_usuario(n) for n in ("ana", "bob", "carlos"))
    item = Item.objects.create(titulo="Livro só da Ana")
    reg = Registro.objects.create(
        usuario=ana, item=item, notas="SEGREDO-NOTA", visibilidade="privado"
    )
    col = Colecao.objects.create(usuario=ana, nome="SEGREDO-COLECAO", visibilidade="privado")
    sec = Secao.objects.create(colecao=col, nome="SEGREDO-SECAO")
    ent = Entrada.objects.create(colecao=col, registro=reg, secao=sec, nota="SEGREDO-ENTRADA")
    ses = Sessao.objects.create(
        usuario=ana, registro=reg, data=dt.date.today(), minutos=30, nota="SEGREDO-SESSAO"
    )
    car = Cartao.objects.create(usuario=ana, registro=reg, frente="SEGREDO-CARTAO")
    anot = Anotacao.objects.create(usuario=ana, registro=reg, colecao=col,
                                    texto="SEGREDO-ANOTACAO", fixada=True)
    mr = MetaRecorte.objects.create(usuario=ana, recorte="tipo:livro", valor=3)
    ma = MetaAnual.objects.create(usuario=ana, ano=dt.date.today().year, quantidade=5)
    ind = Indicacao.objects.create(de=ana, para=carlos, item=item)
    des = Desafio.objects.create(proponente=ana, convidado=carlos, dias=7)
    citado = Item.objects.create(titulo="SEGREDO-CITADO")
    Registro.objects.create(usuario=ana, item=citado, visibilidade="privado")
    ref = Referencia.objects.create(item=item, alvo=citado, origem="manual", criado_por=ana)
    reg_citado = Registro.objects.get(usuario=ana, item=citado)
    con = Consulta.objects.create(usuario=ana, de=reg, para=reg_citado, nota="SEGREDO-CONSULTA")
    link = Consulta.objects.create(usuario=ana, de=reg, url="https://exemplo.org/segredo",
                                   titulo="SEGREDO-LINK", nota="SEGREDO-LINK-NOTA")
    ids = {
        "registro_id": [reg.id],
        "item_id": [item.id],
        "colecao_id": [col.id],
        "secao_id": [sec.id],
        "entrada_id": [ent.id],
        "sessao_id": [ses.id],
        "cartao_id": [car.id],
        "anotacao_id": [anot.id],
        "indicacao_id": [ind.id],
        "desafio_id": [des.id],
        "ref_id": [ref.id],
        "consulta_id": [con.id, link.id],
        "meta_id": [mr.id, ma.id],
        "autor_id": [999999],
        "veiculo_id": [999999],
        "username": ["ana"],
        "tabela": ["autores"],
    }
    objetos = {
        "reg": reg, "col": col, "sec": sec, "ent": ent, "ses": ses, "car": car,
        "mr": mr, "ma": ma, "ind": ind, "des": des, "ref": ref,
        "con": con, "link": link, "anot": anot,
    }
    return bob, ids, objetos


def _urls(ids):
    """Cada rota com parâmetro, preenchida com os ids da Ana; e as que não deu para preencher."""
    urls, sem_id = [], set()
    for rota in _rotas(get_resolver()):
        if rota.startswith("admin"):
            continue
        params = PARAMETRO.findall(rota)
        if not params:
            continue
        faltando = [p for p in params if p not in ids]
        if faltando:
            sem_id.update(faltando)
            continue
        variantes = [{}]
        for p in params:
            variantes = [{**v, p: valor} for v in variantes for valor in ids[p]]
        for v in variantes:
            url = "/" + PARAMETRO.sub(lambda m, v=v: str(v[m.group(1)]), rota)
            urls.append(url)
    return urls, sem_id


@pytest.mark.django_db
def test_outra_pessoa_nao_ve_nem_muda_nada_privado(client, dados_da_ana):
    bob, ids, o = dados_da_ana
    urls, sem_id = _urls(ids)
    assert not sem_id, f"rota nova com parâmetro sem id na varredura: {sorted(sem_id)}"
    assert len(urls) > 50  # a varredura de fato percorreu as rotas

    client.login(username="bob", password=SENHA)
    vazamentos = []
    for url in urls:
        for metodo in ("get", "post"):
            r = getattr(client, metodo)(url)
            if MARCA in _corpo(r):
                vazamentos.append(f"{metodo.upper()} {url} ({r.status_code})")
    assert vazamentos == []

    # Nada da Ana mudou nem sumiu, e nada dela passou para o Bob.
    assert Registro.objects.filter(
        pk=o["reg"].pk, notas="SEGREDO-NOTA", visibilidade="privado"
    ).exists()
    assert Colecao.objects.filter(
        pk=o["col"].pk, nome="SEGREDO-COLECAO", visibilidade="privado"
    ).exists()
    assert Secao.objects.filter(pk=o["sec"].pk, nome="SEGREDO-SECAO").exists()
    assert Entrada.objects.filter(pk=o["ent"].pk, nota="SEGREDO-ENTRADA").exists()
    assert Sessao.objects.filter(pk=o["ses"].pk, minutos=30).exists()
    assert Cartao.objects.filter(pk=o["car"].pk, frente="SEGREDO-CARTAO").exists()
    assert Anotacao.objects.filter(pk=o["anot"].pk, texto="SEGREDO-ANOTACAO",
                                   fixada=True).exists()
    assert not Anotacao.objects.filter(usuario=bob).exists()
    assert MetaRecorte.objects.filter(pk=o["mr"].pk, valor=3).exists()
    assert MetaAnual.objects.filter(pk=o["ma"].pk, quantidade=5).exists()
    assert Referencia.objects.filter(pk=o["ref"].pk).exists()
    assert Consulta.objects.filter(pk=o["con"].pk, nota="SEGREDO-CONSULTA").exists()
    assert Consulta.objects.filter(pk=o["link"].pk, para=None, nota="SEGREDO-LINK-NOTA").exists()
    assert Indicacao.objects.get(pk=o["ind"].pk).estado == o["ind"].estado
    assert Desafio.objects.get(pk=o["des"].pk).status == o["des"].status
    assert not Registro.objects.filter(usuario=bob).exists()
    assert Sessao.objects.count() == 1
    assert Entrada.objects.count() == 1


@pytest.mark.django_db
def test_post_com_dados_no_objeto_de_outra_pessoa(client, criar_usuario):
    ana, bob = criar_usuario("ana"), criar_usuario("bob")
    reg = Registro.objects.create(
        usuario=ana, item=Item.objects.create(titulo="X"), visibilidade="privado"
    )
    col = Colecao.objects.create(usuario=ana, nome="C", visibilidade="privado")
    reg_bob = Registro.objects.create(usuario=bob, item=Item.objects.create(titulo="Y"))
    client.login(username="bob", password=SENHA)

    client.post(f"/meus/{reg.id}/visibilidade/", {"visibilidade": "publico"})
    client.post(f"/meus/{reg.id}/sessoes/", {"minutos": 15, "data": "2026-12-10"})
    client.post(
        f"/colecoes/{col.id}/adicionar/", {"registro": reg_bob.id, "registros": [reg_bob.id]}
    )

    reg.refresh_from_db()
    assert reg.visibilidade == "privado"
    assert not Sessao.objects.exists()
    assert not Entrada.objects.exists()
