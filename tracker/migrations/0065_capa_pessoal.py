from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tracker", "0064_etapa_producao")]

    operations = [
        migrations.AddField(
            model_name="registro", name="capa_pessoal",
            field=models.BinaryField(blank=True, editable=False, null=True),
        ),
    ]
