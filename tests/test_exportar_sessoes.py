import csv
import io
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from tracker import colecoes, estudo, exportar_sessoes, servicos
from tracker.models import TipoColecao


def _dados(logado):
    ana = logado("ana")
    ana.email = "ana@ex.org"
    ana.save()
    g, _ = servicos.adicionar(ana, "https://g.org", titulo="Gemini, conversa", tipo="pratica",
                              topicos=["inglês"])
    c = colecoes.criar_colecao(ana, "Inglês", TipoColecao.TRILHA)
    colecoes.adicionar_a_colecao(ana, c.id, g.id)
    dia = timezone.localdate() - timedelta(days=1)
    estudo.registrar_sessao(ana, g.id, 30, data=dia, nota="phrasal verbs")
    estudo.registrar_sessao(ana, g.id, 15, data=dia)
    estudo.iniciar_cronometro(ana, g.id, agora=timezone.now() - timedelta(minutes=50))
    estudo.parar_cronometro(ana, nota="linha 1\nlinha 2")
    return ana


def test_csv_no_formato_do_toggl(client, logado):
    _dados(logado)
    r = client.get(reverse("exportar_sessoes_csv"))
    assert r["Content-Type"].startswith("text/csv")
    linhas = list(csv.DictReader(io.StringIO(r.content.decode())))
    assert list(linhas[0]) == exportar_sessoes.CABECALHO
    a, b, c = linhas
    # sessões sem hora: 08:00 e logo depois, sem sobrepor
    assert (a["Start time"], a["End time"], a["Duration"]) == ("08:00:00", "08:30:00", "00:30:00")
    assert (b["Start time"], b["End time"]) == ("08:30:00", "08:45:00")
    assert a["Project"] == "Inglês" and a["Tags"] == "inglês" and a["Email"] == "ana@ex.org"
    assert a["Description"] == "Gemini, conversa — phrasal verbs"
    # a do cronômetro tem hora real e nota numa linha só
    assert c["Duration"] == "00:50:00" and c["Description"].endswith("linha 1 linha 2")


def test_ics_valido_com_um_evento_por_sessao(client, logado):
    _dados(logado)
    texto = client.get(reverse("exportar_sessoes_ics")).content.decode()
    assert texto.startswith("BEGIN:VCALENDAR\r\n") and texto.endswith("END:VCALENDAR\r\n")
    assert texto.count("BEGIN:VEVENT") == 3
    assert "SUMMARY:📚 Gemini\\, conversa" in texto
    assert exportar_sessoes._escapar("a;b") == r"a\;b"
    assert "DESCRIPTION:linha 1\\nlinha 2" in texto
    assert all(len(linha.encode()) <= 75 for linha in texto.split("\r\n"))


def test_exportacao_exige_login(client):
    assert client.get(reverse("exportar_sessoes_csv")).status_code == 302
