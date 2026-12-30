import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tracker", "0066_perfil_nome_autor_producao")]

    operations = [
        migrations.AddField(
            model_name="cartao", name="colecao",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="cartoes", to="tracker.colecao", verbose_name="coleção",
            ),
        ),
    ]
