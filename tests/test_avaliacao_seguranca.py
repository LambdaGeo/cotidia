"""Achados da avaliação de segurança de 25/12/2026 (antes de congelar o app para a turma).

A2 ("Sou eu") e A3 (casar pelo título) estão em test_publicacoes e test_importar_outros.
Aqui: A1, os leitores da importação, que ficavam lentos demais com arquivos feitos de
propósito (o tempo crescia com o quadrado do tamanho e travava o app para todos), e B1, o
envio grande que ia inteiro para o disco antes de ser recusado."""
import time

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from tracker import importar_outros
from tracker.portabilidade import LIMITE_ITENS, ArquivoInvalido


def _cronometrar(funcao):
    inicio = time.perf_counter()
    funcao()
    return time.perf_counter() - inicio


def test_bibtex_grande_le_rapido():
    # Antes: 8,9 s para este arquivo de 1,1 MB (as entradas sem título não contavam no limite).
    texto = "@misc{a,x=1,}\n" * 80_000
    assert _cronometrar(lambda: list(importar_outros._bib_entradas(texto))) < 2


def test_bibtex_com_chave_aberta_nao_rele_o_arquivo():
    # Cada "@" seguinte relia o valor aberto até o fim do arquivo.
    texto = "@misc{a, title={aberto\n" * 20_000
    assert _cronometrar(lambda: list(importar_outros._bib_entradas(texto))) < 2


def test_entradas_sem_titulo_contam_no_limite():
    texto = "@misc{a,x=1,}\n" * (LIMITE_ITENS + 1)
    with pytest.raises(ArquivoInvalido, match="entradas"):
        importar_outros.ler(texto)


def test_ris_com_muitas_linhas_continuadas_le_rapido():
    # Antes: 4 s para 400 mil linhas continuadas (minutos em 5 MB).
    texto = "TY  - JOUR\nTI  - Título\n" + "a\n" * 400_000 + "ER  - \n"
    registros = []
    assert _cronometrar(lambda: registros.extend(importar_outros._ris_registros(texto))) < 2
    assert registros[0]["TI"][0].startswith("Título a a")


def test_ris_junta_a_linha_continuada():
    texto = "TY  - JOUR\nTI  - Um título\n  que continua\nAU  - Silva, Ana\nER  - \n"
    (registro,) = importar_outros._ris_registros(texto)
    assert registro["TI"] == ["Um título que continua"] and registro["AU"] == ["Silva, Ana"]


def test_anki_com_lacuna_aberta_le_rapido():
    # Antes: 64 s para este arquivo de 117 KB, com o app parado para todos.
    texto = "#separator:tab\n" + ("{{c1::" + ":" * 40_000 + "\tverso\n") * 3
    assert _cronometrar(lambda: importar_outros.ler(texto)) < 2


@pytest.mark.parametrize("texto, esperado", [
    ("{{c1::Brasília::capital}} é a capital", ("[capital] é a capital", "Brasília é a capital")),
    ("a {{c1::x}} b {{c2::y::dica}} c", ("a […] b [dica] c", "a x b y c")),
    ("{{c1::aberta", ("{{c1::aberta", "{{c1::aberta")),
    ("{{c12::a::b::c}} fim", ("[b::c] fim", "a fim")),
])
def test_cloze_como_antes(texto, esperado):
    assert importar_outros._cloze(texto) == esperado


def test_csv_com_campo_enorme_vira_mensagem():
    texto = "Title,Exclusive Shelf\n\"" + "x" * 200_000 + "\",read\n"
    with pytest.raises(ArquivoInvalido):
        importar_outros.ler(texto)


def test_envio_grande_demais_nao_vai_para_o_disco(client, logado, settings):
    settings.ENVIO_MAXIMO_MB = 1
    logado("ana")
    grande = SimpleUploadedFile("x.bib", b"a" * (3 * 1024 * 1024))
    resposta = client.post("/conta/importar/", {"arquivo": grande}, follow=True)
    assert "o arquivo passa de 5 MB" in resposta.content.decode()


def test_envio_normal_continua_passando(client, logado):
    logado("ana")
    arquivo = SimpleUploadedFile("x.bib", b"@book{a, title={Livro}, author={Silva, Ana}}\n")
    resposta = client.post("/conta/importar/", {"arquivo": arquivo})
    assert resposta.status_code == 200 and "Livro" in resposta.content.decode()
