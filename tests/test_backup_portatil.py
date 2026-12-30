import io
import json
import zipfile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from tracker import backup_portatil
from tracker.models import Item, Registro
from tracker.portabilidade import ArquivoInvalido


def _imagem(cor):
    buf = io.BytesIO()
    Image.new("RGB", (40, 60), cor).save(buf, "WEBP")
    return buf.getvalue()


@pytest.mark.django_db
def test_zip_portatil_previa_restauracao_e_privacidade(client, criar_usuario, logado):
    origem = criar_usuario("origem")
    destino = logado("destino")
    item = Item.objects.create(titulo="Artigo", doi="10.1234/backup")
    antigo = Registro.objects.create(usuario=origem, item=item, capa_pessoal=_imagem("red"),
                                     producao=True, etapa_producao="planejada")
    conteudo = backup_portatil.exportar(origem)
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        m = json.loads(z.read("manifesto.json"))
        assert m["formato"] == "cotidia-backup" and m["versao"] == 1
        assert m["capas"][0]["item"] == "i1"
        assert z.read("capas/1.png").startswith(b"\x89PNG")
    assert client.get(f"/meus/{antigo.pk}/capa-pessoal.webp").status_code == 404
    upload = SimpleUploadedFile("backup.zip", conteudo, content_type="application/zip")
    resp = client.post("/conta/importar/", {"arquivo": upload})
    assert resp.status_code == 200
    assert not Registro.objects.filter(usuario=destino).exists()
    assert client.post("/conta/importar/confirmar/").status_code == 302
    novo = Registro.objects.get(usuario=destino)
    assert novo.capa_pessoal and novo.etapa_producao == "planejada"
    assert novo.item_id == item.pk and not novo.item.capa
    resp = client.get(f"/meus/{novo.pk}/capa-pessoal.webp")
    assert resp.status_code == 200 and resp["Cache-Control"] == "private, no-store"
    Registro.objects.filter(pk=novo.pk).update(capa_pessoal=_imagem("blue"))
    resumo = backup_portatil.importar(destino, conteudo)
    assert resumo.capas_preservadas == 1 and resumo.capas_novas == 0
    novo.refresh_from_db()
    assert bytes(novo.capa_pessoal) == _imagem("blue")


@pytest.mark.django_db
def test_zip_rejeita_caminhos_e_hashs_invalidos(criar_usuario):
    usuario = criar_usuario("origem")
    conteudo = backup_portatil.exportar(usuario)
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        arquivos = {n: z.read(n) for n in z.namelist()}
    for extra in ("../fora.png", "capas/1.png"):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for n, dados in arquivos.items():
                z.writestr(n, dados)
            z.writestr(extra, b"x")
        with pytest.raises(ArquivoInvalido):
            backup_portatil.ler(buf.getvalue())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("manifesto.json", arquivos["manifesto.json"])
        z.writestr("cotidia.json", b"{}")
    with pytest.raises(ArquivoInvalido):
        backup_portatil.ler(buf.getvalue())
