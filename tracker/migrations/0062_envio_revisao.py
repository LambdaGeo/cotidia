import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0061_perfil_registro_revisao"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EnvioRevisao",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name="ID")),
                ("chave", models.CharField(max_length=64)),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,
                                              related_name="+", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "envio da revisão",
                "verbose_name_plural": "envios da revisão",
                "constraints": [
                    models.UniqueConstraint(fields=("usuario", "chave"),
                                            name="envio_revisao_unico"),
                ],
            },
        ),
    ]
