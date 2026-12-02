"""Exportar as sessões de estudo para outros apps (ADR 0038).

- CSV no formato do relatório detalhado do Toggl Track (cabeçalhos em inglês), que o
  importador do Toggl reconhece e que Clockify e Kimai também aceitam.
- iCalendar (.ics): cada sessão vira um evento, para ver o estudo na agenda.

Sessões sem hora de início (lançadas à mão, ou de antes de a hora ser guardada) recebem
um horário nominal: a partir das 08:00 do dia, uma depois da outra, sem sobreposição.
"""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from django.utils import timezone

from .models import Sessao, TipoItem

INICIO_NOMINAL = time(8, 0)
CABECALHO = ["User", "Email", "Client", "Project", "Task", "Description", "Billable",
             "Start date", "Start time", "End date", "End time", "Duration", "Tags"]


@dataclass
class Linha:
    sessao: Sessao
    inicio: datetime  # no fuso local
    fim: datetime
    projeto: str
    tags: list[str]

    @property
    def descricao(self) -> str:
        titulo = self.sessao.registro.item.titulo
        nota = " ".join(self.sessao.nota.split())
        return f"{titulo} — {nota}" if nota else titulo


def linhas(usuario) -> list[Linha]:
    sessoes = list(
        Sessao.objects.filter(usuario=usuario)
        .select_related("registro__item")
        .prefetch_related("registro__topicos", "registro__entradas__colecao")
        .order_by("data", "inicio", "id"))
    tipos = dict(TipoItem.choices)
    proximo = defaultdict(lambda: None)  # por dia: onde começa a próxima sessão nominal
    resultado = []
    for s in sessoes:
        if s.inicio:
            inicio = timezone.localtime(s.inicio)
        else:
            inicio = proximo[s.data] or timezone.make_aware(
                datetime.combine(s.data, INICIO_NOMINAL))
        fim = inicio + timedelta(minutes=s.minutos)
        if not s.inicio:
            proximo[s.data] = fim
        colecoes = sorted(e.colecao.nome for e in s.registro.entradas.all())
        projeto = colecoes[0] if colecoes else tipos.get(s.registro.item.tipo, "Estudo")
        resultado.append(Linha(s, inicio, fim, projeto,
                               sorted(t.nome for t in s.registro.topicos.all())))
    return resultado


def _duracao(minutos: int) -> str:
    return f"{minutos // 60:02d}:{minutos % 60:02d}:00"


def csv_toggl(usuario) -> str:
    saida = io.StringIO()
    w = csv.writer(saida)
    w.writerow(CABECALHO)
    nome = usuario.get_full_name() or usuario.username
    for li in linhas(usuario):
        w.writerow([nome, usuario.email, "Academic Tracker", li.projeto, "", li.descricao, "No",
                    li.inicio.strftime("%Y-%m-%d"), li.inicio.strftime("%H:%M:%S"),
                    li.fim.strftime("%Y-%m-%d"), li.fim.strftime("%H:%M:%S"),
                    _duracao(li.sessao.minutos), ", ".join(li.tags)])
    return saida.getvalue()


def _escapar(texto: str) -> str:
    """RFC 5545: escapa barra, ponto e vírgula, vírgula e quebras de linha."""
    for de, para in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"),
                     ("\r\n", "\\n"), ("\n", "\\n")):
        texto = texto.replace(de, para)
    return texto


def _dobrar(linha: str) -> str:
    """RFC 5545: linhas de no máximo 75 octetos, continuadas com um espaço."""
    partes, atual = [], b""
    for ch in linha:
        b = ch.encode()
        if len(atual) + len(b) > (75 if not partes else 74):
            partes.append(atual.decode())
            atual = b""
        atual += b
    partes.append(atual.decode())
    return "\r\n ".join(partes)


def ics(usuario) -> str:
    def utc(d: datetime) -> str:
        return d.astimezone(timezone.UTC).strftime("%Y%m%dT%H%M%SZ")

    agora = utc(timezone.now())
    eventos = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//LambdaGeo//Academic Tracker//PT",
               "CALSCALE:GREGORIAN", "X-WR-CALNAME:Estudo (Academic Tracker)"]
    for li in linhas(usuario):
        s = li.sessao
        eventos += [
            "BEGIN:VEVENT",
            f"UID:sessao-{s.id}@academic-tracker",
            f"DTSTAMP:{agora}",
            f"DTSTART:{utc(li.inicio)}",
            f"DTEND:{utc(li.fim)}",
            _dobrar(f"SUMMARY:{_escapar('📚 ' + s.registro.item.titulo)}"),
            *([_dobrar(f"DESCRIPTION:{_escapar(s.nota)}")] if s.nota else []),
            _dobrar(f"CATEGORIES:{_escapar(li.projeto)}"),
            "END:VEVENT",
        ]
    eventos.append("END:VCALENDAR")
    return "\r\n".join(eventos) + "\r\n"
