"""Marcas das anotações: emojis viram palavras (ADR 0069).

📌 → "Resumo: ", 💡 → "Ideia: ", ❓ → "Dúvida: ", só no começo da linha. O leitor continua
aceitando os emojis, então desfazer a migração não é preciso: a volta não mexe em nada.
"""

import re

from django.db import migrations

TROCAS = {"📌": "Resumo: ", "💡": "Ideia: ", "❓": "Dúvida: "}
_MARCA = re.compile(r"(?m)^([ \t]*)([📌💡❓])[ \t]*")


def converter(texto: str) -> str:
    return _MARCA.sub(lambda m: m.group(1) + TROCAS[m.group(2)], texto)


def adiante(apps, schema_editor):
    for nome in ("Sessao", "Cronometro"):
        Modelo = apps.get_model("tracker", nome)
        for obj in Modelo.objects.exclude(nota="").iterator():
            nova = converter(obj.nota)
            if nova != obj.nota:
                Modelo.objects.filter(pk=obj.pk).update(nota=nova[:2000])


class Migration(migrations.Migration):
    dependencies = [("tracker", "0035_colecao_sem_tipo")]
    operations = [migrations.RunPython(adiante, migrations.RunPython.noop)]
