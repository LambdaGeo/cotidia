from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tracker", "0063_anotacao")]

    operations = [
        migrations.AddField(
            model_name="registro",
            name="etapa_producao",
            field=models.CharField(
                "etapa de produção",
                choices=[
                    ("indefinida", "A definir"), ("planejada", "Planejada"),
                    ("produzindo", "Em produção"), ("pausada", "Em espera"),
                    ("concluida", "Concluída"), ("publicada", "Publicada"),
                ],
                default="indefinida", max_length=12,
            ),
        ),
    ]
