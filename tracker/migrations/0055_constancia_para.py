from django.db import migrations, models


def de_booleano(apps, schema_editor):
    """Quem mostrava a constância continua mostrando a todos com login; quem escondia
    continua escondendo (ADR 0117)."""
    Perfil = apps.get_model("tracker", "Perfil")
    Perfil.objects.filter(mostrar_constancia=True).update(constancia_para="todos")
    Perfil.objects.filter(mostrar_constancia=False).update(constancia_para="ninguem")


def para_booleano(apps, schema_editor):
    Perfil = apps.get_model("tracker", "Perfil")
    Perfil.objects.update(mostrar_constancia=False)
    Perfil.objects.filter(constancia_para="todos").update(mostrar_constancia=True)


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0054_cartao_rotulos_neutros"),
    ]

    operations = [
        migrations.AddField(
            model_name="perfil",
            name="constancia_para",
            field=models.CharField(
                choices=[("ninguem", "Só eu"), ("amigos", "Amigos"),
                         ("todos", "Todos com login")],
                default="amigos", max_length=10,
                help_text="Quem vê ofensiva, horas e calendário no seu perfil.",
                verbose_name="quem vê minha constância",
            ),
        ),
        migrations.RunPython(de_booleano, para_booleano),
        migrations.RemoveField(model_name="perfil", name="mostrar_constancia"),
    ]
