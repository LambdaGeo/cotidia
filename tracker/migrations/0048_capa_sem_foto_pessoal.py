"""A foto pessoal de capa sai, e a capa oficial passa a dar a cor da lombada (ADR 0100).

Antes de tirar o campo, os arquivos das fotos pessoais são apagados do disco; os itens que
já têm capa oficial ganham a cor da lombada. Não há volta para as fotos apagadas."""

from django.db import migrations, models


def apagar_fotos_e_colorir(apps, schema_editor):
    from tracker.capas import cor_da_lombada

    Registro = apps.get_model("tracker", "Registro")
    for r in Registro.objects.exclude(capa="").only("id", "capa"):
        try:
            r.capa.storage.delete(r.capa.name)
        except OSError:
            pass  # arquivo já sumiu: o campo sai de qualquer jeito
    Item = apps.get_model("tracker", "Item")
    for item in Item.objects.exclude(capa="").only("id", "capa"):
        try:
            with item.capa.open("rb") as f:
                cor = cor_da_lombada(f.read())
        except (OSError, ValueError):
            continue
        if cor:
            Item.objects.filter(pk=item.pk).update(cor_capa=cor)


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0047_perfil_permissao_moderar"),
    ]

    operations = [
        migrations.AddField(
            model_name="item",
            name="cor_capa",
            field=models.CharField(blank=True, editable=False, max_length=7),
        ),
        migrations.RunPython(apagar_fotos_e_colorir, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="registro",
            name="capa",
        ),
    ]
