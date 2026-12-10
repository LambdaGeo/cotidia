"""Coleção sem tipo (ADR 0059).

Antes de apagar `Colecao.tipo` e `Entrada.situacao`, a situação dos projetos que a usavam
de fato (mais de uma situação na mesma coleção) vira seções: "Em uso", "Em avaliação" e
"Descartados". Itens que já estavam numa seção mantêm a seção e ganham a situação na nota.
"""

from django.db import migrations

ROTULOS = {"em_uso": "Em uso", "avaliando": "Em avaliação", "descartada": "Descartados"}
ORDEM = ["em_uso", "avaliando", "descartada"]


def situacao_para_secoes(apps, schema_editor):
    Colecao = apps.get_model("tracker", "Colecao")
    Secao = apps.get_model("tracker", "Secao")
    for c in Colecao.objects.filter(tipo="projeto"):
        entradas = list(c.entradas.all())
        if len({e.situacao for e in entradas}) <= 1:
            continue  # todas iguais: a situação não dizia nada
        proxima = (c.secoes.order_by("-ordem").values_list("ordem", flat=True).first() or 0) + 1
        criadas = {}
        for sit in ORDEM:
            if any(e.situacao == sit and e.secao_id is None for e in entradas):
                criadas[sit] = Secao.objects.create(colecao=c, nome=ROTULOS[sit], ordem=proxima)
                proxima += 1
        for e in entradas:
            if e.secao_id is None:
                e.secao = criadas[e.situacao]
            else:
                rotulo = ROTULOS.get(e.situacao, e.situacao)
                e.nota = f"Situação no projeto: {rotulo}." + (f"\n\n{e.nota}" if e.nota else "")
            e.save(update_fields=["secao", "nota"])


def checar_chaves_agora(apps, schema_editor):
    """No PostgreSQL, as chaves estrangeiras criadas acima só são conferidas no fim da
    transação, e ele não deixa alterar a tabela com essa conferência pendente (ADR 0095)."""
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")


class Migration(migrations.Migration):
    dependencies = [("tracker", "0034_rotulo_trilha")]

    operations = [
        migrations.RunPython(situacao_para_secoes, migrations.RunPython.noop),
        migrations.RunPython(checar_chaves_agora, migrations.RunPython.noop),
        migrations.RemoveField(model_name="colecao", name="tipo"),
        migrations.RemoveField(model_name="entrada", name="situacao"),
    ]
