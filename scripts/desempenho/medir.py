"""Mede consultas, tempo e tamanho de 22 páginas, logado como "eu" (veja docs/desempenho.md).

    python manage.py shell < scripts/desempenho/medir.py

Variável: DETALHE=40 mostra as consultas repetidas das páginas com mais de 40 consultas.
"""

import os
import statistics
import time
from collections import Counter

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client
from django.urls import reverse

from tracker import models as m

U = get_user_model()
eu = U.objects.get(username="eu")
amigo = U.objects.filter(seguidores__seguidor=eu).order_by("id").first()
reg = m.Registro.objects.filter(usuario=eu).order_by("id").first()
col = m.Colecao.objects.filter(usuario=eu).order_by("id").first()
autor = m.Autoria.objects.filter(item=reg.item).first().autor
veic = reg.item.onde

PAGINAS = [
    ("início", "/"),
    ("meus itens", reverse("meus_itens")),
    ("meus itens (tabela)", reverse("meus_itens") + "?visao=tabela"),
    ("progresso", reverse("progresso")),
    ("sessões", reverse("sessoes")),
    ("caderno", reverse("caderno")),
    ("caderno (tudo)", reverse("caderno") + "?periodo=tudo"),
    ("cartões", reverse("cartoes")),
    ("revisar cartões", reverse("revisar_cartoes")),
    ("coleções", reverse("colecoes")),
    ("uma coleção", reverse("colecao", args=[col.id])),
    ("amigos (feed)", reverse("feed")),
    ("pessoas", reverse("pessoas")),
    ("perfil de amigo", reverse("perfil", args=[amigo.username])),
    ("meu perfil", reverse("perfil", args=["eu"])),
    ("item", reverse("item", args=[reg.item_id])),
    ("editar registro", reverse("editar_registro", args=[reg.id])),
    ("diário do item", reverse("diario", args=[reg.id])),
    ("autor", reverse("autor", args=[autor.id])),
    ("veículo", reverse("veiculo", args=[veic.id])),
    ("conta", reverse("conta")),
    ("lançar sessão", reverse("lancar_sessao_geral")),
    ("sessões.csv", reverse("exportar_sessoes_csv")),
]


def tamanho(resposta) -> int:
    if getattr(resposta, "streaming", False):
        return len(b"".join(resposta.streaming_content))
    return len(resposta.content)


c = Client()
c.force_login(eu)
print(f"{'página':24} {'status':>6} {'consultas':>9} {'ms med':>8} {'KB html':>8}")
for nome, url in PAGINAS:
    c.get(url)  # aquece
    consultas = []

    # CaptureQueriesContext não serve com o Client: o sinal request_started limpa o log.
    def anota(execute, sql, params, many, context, _q=consultas):
        _q.append(sql)
        return execute(sql, params, many, context)

    with connection.execute_wrapper(anota):
        r = c.get(url)
    tempos = []
    for _ in range(5):
        t = time.perf_counter()
        c.get(url)
        tempos.append((time.perf_counter() - t) * 1000)
    print(f"{nome:24} {r.status_code:>6} {len(consultas):>9} "
          f"{statistics.median(tempos):>8.0f} {tamanho(r) / 1024:>8.0f}")
    limite = os.environ.get("DETALHE")
    if limite and len(consultas) > int(limite):
        for sql, n in Counter(s[:160] for s in consultas).most_common(4):
            if n > 2:
                print(f"     {n}× {sql}")
