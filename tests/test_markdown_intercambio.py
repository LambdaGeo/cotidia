import io
import zipfile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from tracker import markdown_intercambio, portabilidade
from tracker.models import Anotacao


def _zip(*entradas):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for nome, texto in entradas:
            z.writestr(nome, texto)
    return buffer.getvalue()


def test_notion_obsidian_idempotentes(criar_usuario):
    u = criar_usuario("ana")
    zipado = _zip(("Trilha/Álgebra.md", "# Álgebra\n**mapas**"),
                   ("Trilha/Imagem.png", b"imagem"), (".obsidian/config.json", "{}"))
    dados = markdown_intercambio.importar(zipado, "notas.zip")
    assert dados["colecoes"][0]["nome"] == "Trilha"
    assert dados["_anotacoes"][0]["titulo"] == "Álgebra"
    assert dados["_anotacoes"][0]["texto"] == "# Álgebra\n**mapas**"
    assert dados["_anotacoes"][0]["_id_local"].startswith("md:")
    assert portabilidade.importar(u, dados).anotacoes_novas == 1
    assert portabilidade.importar(u, dados).anotacoes_novas == 0
    assert u.anotacoes.get().colecao.nome == "Trilha"
    assert any("anexos" in a for a in dados["avisos"])


@pytest.mark.parametrize("nome", ["../x.md", "/x.md", "C:/x.md", "a\\x.md"])
def test_zip_caminho_invalido(nome):
    with pytest.raises(portabilidade.ArquivoInvalido):
        markdown_intercambio.importar(_zip((nome, "nota")), "notas.zip")


def test_zip_limite():
    grande = b"x" * (portabilidade.TAMANHO_MAXIMO + 1)
    with pytest.raises(portabilidade.ArquivoInvalido):
        markdown_intercambio.importar(_zip(("anexo.bin", grande), ("nota.md", "texto")), "x.zip")


def test_previa_confirmacao_e_download(client, logado, criar_usuario):
    u = logado("ana")
    arquivo = SimpleUploadedFile("nota.md", b"# Ideia\n**texto**")
    url = reverse("importar_anotacoes")
    r = client.post(url, {"arquivo": arquivo, "organizar": "on"})
    assert r.status_code == 200
    assert r.context["resumo"].anotacoes_novas == 1
    assert u.anotacoes.count() == 0
    confirmar = reverse("confirmar_anotacoes")
    assert client.post(confirmar, {"token": "errado"}).status_code == 302
    assert u.anotacoes.count() == 0
    assert client.post(confirmar, {"token": r.context["token"]}).status_code == 302
    nota = u.anotacoes.get()
    resposta = client.get(reverse("exportar_anotacao_md", args=[nota.pk]))
    assert resposta.status_code == 200
    assert resposta.content.decode() == "# Ideia\n**texto**"
    outra = Anotacao.objects.create(usuario=criar_usuario("bia"), texto="privada")
    assert client.get(reverse("exportar_anotacao_md", args=[outra.pk])).status_code == 404
