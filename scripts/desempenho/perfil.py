"""Separa o tempo de SQL e de Python de algumas páginas (veja docs/desempenho.md).

    PAGS=colecao,caderno python manage.py shell < scripts/desempenho/perfil.py

Páginas: colecao, caderno, cartoes, editar, meus, perfil, inicio.
"""

import cProfile
import io
import os
import pstats
import time
from collections import defaultdict

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client
from django.urls import reverse

from tracker import models as m

eu = get_user_model().objects.get(username="eu")
reg = m.Registro.objects.filter(usuario=eu).order_by("id").first()
col = m.Colecao.objects.filter(usuario=eu).order_by("id").first()
URLS = {
    "colecao": reverse("colecao", args=[col.id]),
    "caderno": reverse("caderno"),
    "cartoes": reverse("cartoes"),
    "editar": reverse("editar_registro", args=[reg.id]),
    "meus": reverse("meus_itens"),
    "perfil": reverse("perfil", args=["eu"]),
    "inicio": "/",
}

c = Client()
c.force_login(eu)
for pagina in os.environ.get("PAGS", "colecao,caderno").split(","):
    url = URLS[pagina]
    c.get(url)  # aquece
    tempo_sql = defaultdict(float)
    total_consultas = [0]

    def cronometra(execute, sql, params, many, context, _t=tempo_sql, _n=total_consultas):
        inicio = time.perf_counter()
        resultado = execute(sql, params, many, context)
        _t[sql[:110]] += time.perf_counter() - inicio
        _n[0] += 1
        return resultado

    perfilador = cProfile.Profile()
    inicio = time.perf_counter()
    with connection.execute_wrapper(cronometra):
        perfilador.enable()
        c.get(url)
        perfilador.disable()
    total = time.perf_counter() - inicio
    print(f"== {pagina}: total {total * 1000:.0f} ms, "
          f"SQL {sum(tempo_sql.values()) * 1000:.0f} ms em {total_consultas[0]} consultas")
    for sql, segundos in sorted(tempo_sql.items(), key=lambda x: -x[1])[:3]:
        print(f"   {segundos * 1000:6.0f} ms  {sql}")
    saida = io.StringIO()
    pstats.Stats(perfilador, stream=saida).sort_stats("cumulative").print_stats(
        "tracker|markdown|template", 14)
    linhas = [li for li in saida.getvalue().splitlines() if "tracker" in li or "markdown" in li]
    print("\n".join(linhas)[:2500])
