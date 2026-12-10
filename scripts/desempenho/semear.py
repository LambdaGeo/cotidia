"""Gera dados falsos de anos de uso para medir desempenho (veja docs/desempenho.md).

    ESCALA=grande python manage.py shell < scripts/desempenho/semear.py

ESCALA=hoje fica perto do volume atual; ESCALA=grande simula alguns anos (15 mil itens,
300 pessoas; na conta "eu", 600 itens, 5 mil sessões, 1.500 cartões, 30 coleções de 40
entradas). Use um banco vazio, nunca o de produção: todas as contas têm a mesma senha.
"""
import datetime as dt
import os
import random

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.db import transaction

from tracker import models as m
from tracker.normalizacao import chave_autor, chave_texto

random.seed(1)
U = get_user_model()
ESC = os.environ.get("ESCALA", "hoje")
P = {
    "hoje": dict(itens=150, autores=120, veiculos=30, outros=5, seguindo=3, meus=60,
                 sess=230, cartoes=40, colecoes=4, ent=10, topicos=15, reg_outros=15,
                 sess_outros=30, dias=120),
    "grande": dict(itens=15000, autores=8000, veiculos=1500, outros=300, seguindo=100,
                   meus=600, sess=5000, cartoes=1500, colecoes=30, ent=40, topicos=80,
                   reg_outros=50, sess_outros=200, dias=3 * 365),
}[ESC]
hoje = dt.date.today()
TIPOS = [t for t, _ in m.TipoItem.choices]
STATUS = [s for s, _ in m.Status.choices]
SENHA = make_password("senha-de-teste-123")

with transaction.atomic():
    eu = U.objects.create(username="eu", password=SENHA, first_name="Eu", last_name="Mesmo")
    outros = U.objects.bulk_create(
        [U(username=f"u{i}", password=SENHA, first_name=f"Pessoa{i}") for i in range(P["outros"])])
    todos = [eu] + outros
    m.Perfil.objects.bulk_create([
        m.Perfil(usuario=u, visibilidade_padrao="publico", compartilhar_minutos=True,
                 ocultar_proximos_passos=True, avatar="gato", cor_avatar="verde")
        for u in todos])
    seg = random.sample(outros, P["seguindo"])
    m.Seguir.objects.bulk_create([m.Seguir(seguidor=eu, seguido=o) for o in seg]
                                 + [m.Seguir(seguidor=o, seguido=eu) for o in seg])

    autores = m.Autor.objects.bulk_create([
        m.Autor(nome=f"Nome{i}", sobrenome=f"Sobrenome{i}",
                chave=chave_autor(f"Nome{i}", f"Sobrenome{i}"))
        for i in range(P["autores"])])
    veics = m.Veiculo.objects.bulk_create([
        m.Veiculo(nome=f"Revista {i}", categoria="periodico", chave=chave_texto(f"Revista {i}"))
        for i in range(P["veiculos"])])
    itens = m.Item.objects.bulk_create([
        m.Item(titulo=f"Título do item número {i} sobre um assunto", tipo=random.choice(TIPOS),
               ano=random.randint(1980, 2026), paginas_total=random.randint(50, 900),
               onde=random.choice(veics), criado_por=random.choice(todos))
        for i in range(P["itens"])])
    m.Autoria.objects.bulk_create([
        m.Autoria(item=it, autor=a, ordem=k)
        for it in itens for k, a in enumerate(random.sample(autores, random.randint(1, 3)))])
    topicos = m.Topico.objects.bulk_create(
        [m.Topico(nome=f"tópico {i}") for i in range(P["topicos"])])

    regs = []
    for u, n in [(eu, P["meus"])] + [(o, P["reg_outros"]) for o in outros]:
        for it in random.sample(itens, n):
            regs.append(m.Registro(
                usuario=u, item=it, status=random.choice(STATUS),
                visibilidade="publico", posicao=random.randint(0, 50),
                total=random.randint(60, 900), avaliacao=random.choice([None, 3, 4, 5]),
                iniciado_em=hoje - dt.timedelta(days=random.randint(0, P["dias"])),
                meta_semanal=random.choice([None, None, None, 3, 7])))
    regs = m.Registro.objects.bulk_create(regs, batch_size=2000)
    meus = [r for r in regs if r.usuario_id == eu.id]
    Through = m.Registro.topicos.through
    Through.objects.bulk_create([
        Through(registro_id=r.id, topico_id=t.id)
        for r in regs for t in random.sample(topicos, random.randint(0, 3))], batch_size=5000)

    por_usuario = {}
    for r in regs:
        por_usuario.setdefault(r.usuario_id, []).append(r)
    sess = []
    for u in todos:
        n = P["sess"] if u is eu else P["sess_outros"]
        rs = por_usuario[u.id]
        for _ in range(n):
            d = hoje - dt.timedelta(days=random.randint(0, P["dias"]))
            sess.append(m.Sessao(usuario=u, registro=random.choice(rs), data=d,
                                 minutos=random.randint(10, 120), nota="Uma nota curta da sessão.",
                                 posicao=random.randint(1, 500)))
    m.Sessao.objects.bulk_create(sess, batch_size=5000)

    cartoes = m.Cartao.objects.bulk_create([
        m.Cartao(usuario=eu, registro=random.choice(meus), frente=f"expressão {i}",
                 chave=f"expressão {i}", verso="significado **com markdown**", exemplo="um exemplo",
                 caixa=random.randint(0, 5),
                 proxima_revisao=hoje + dt.timedelta(days=random.randint(-10, 30)))
        for i in range(P["cartoes"])])
    Ct = m.Cartao.topicos.through
    Ct.objects.bulk_create(
        [Ct(cartao_id=c.id, topico_id=random.choice(topicos).id) for c in cartoes])

    for u in [eu] + seg[:10]:
        rs = por_usuario[u.id]
        for c in range(P["colecoes"] if u is eu else 2):
            col = m.Colecao.objects.create(usuario=u, nome=f"Coleção {c}", visibilidade="publico")
            secs = m.Secao.objects.bulk_create([m.Secao(colecao=col, nome=f"Seção {s}", ordem=s)
                                                for s in range(3)])
            m.Entrada.objects.bulk_create([
                m.Entrada(colecao=col, registro=r, ordem=k, secao=random.choice(secs + [None]))
                for k, r in enumerate(random.sample(rs, min(P["ent"], len(rs))))])

print(ESC, {k.__name__: k.objects.count() for k in
            [U, m.Item, m.Autor, m.Registro, m.Sessao, m.Cartao, m.Colecao, m.Entrada]})
