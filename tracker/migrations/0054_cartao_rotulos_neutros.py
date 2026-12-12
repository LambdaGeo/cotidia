# Rótulos neutros dos cartões (ADR 0115): só verbose_name e help_text, sem mudar colunas.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0053_marca_produzindo"),
    ]

    operations = [
        migrations.AlterField(
            model_name="cartao",
            name="frente",
            field=models.CharField(
                help_text="A pergunta, o termo, a expressão ou o trecho.", max_length=1000
            ),
        ),
        migrations.AlterField(
            model_name="cartao",
            name="verso",
            field=models.TextField(
                blank=True,
                help_text="Resposta, definição, tradução ou comentário.",
                verbose_name="resposta",
            ),
        ),
        migrations.AlterField(
            model_name="cartao",
            name="exemplo",
            field=models.TextField(
                blank=True,
                help_text="Um exemplo, uma frase de uso, uma explicação ou a fonte.",
                verbose_name="contexto",
            ),
        ),
    ]
