from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tracker", "0065_capa_pessoal")]

    operations = [
        migrations.AddField(
            model_name="perfil", name="nome_autor_producao",
            field=models.CharField(blank=True, default="", max_length=200),
        ),
    ]
