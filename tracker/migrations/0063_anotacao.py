import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0062_envio_revisao"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Anotacao",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name="ID")),
                ("id_portatil", models.CharField(default=uuid.uuid4, editable=False, max_length=100)),
                ("titulo", models.CharField("título", blank=True, max_length=200)),
                ("texto", models.TextField(blank=True, max_length=50000)),
                ("fixada", models.BooleanField(default=False)),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                ("atualizado_em", models.DateTimeField(auto_now=True)),
                ("registro", models.ForeignKey(blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL, related_name="anotacoes",
                    to="tracker.registro")),
                ("colecao", models.ForeignKey(blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL, related_name="anotacoes",
                    to="tracker.colecao")),
                ("topicos", models.ManyToManyField(blank=True, related_name="anotacoes",
                    to="tracker.topico")),
                ("usuario", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,
                    related_name="anotacoes", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "anotação",
                "verbose_name_plural": "anotações",
                "ordering": ["-fixada", "-atualizado_em", "-id"],
                "constraints": [
                    models.UniqueConstraint(fields=("usuario", "id_portatil"),
                                            name="anotacao_id_portatil_unico"),
                ],
            },
        ),
    ]
