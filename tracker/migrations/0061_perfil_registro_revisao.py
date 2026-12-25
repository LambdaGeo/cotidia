import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0060_consultas"),
    ]

    operations = [
        migrations.AddField(
            model_name="perfil",
            name="registro_revisao",
            field=models.ForeignKey(
                blank=True,
                editable=False,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="+",
                to="tracker.registro",
            ),
        ),
    ]
