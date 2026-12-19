"""Cria as contas da turma a partir de uma lista e imprime o link de criar senha de cada uma
(ADR 0124). A lógica mora em tracker/turma.py, que também serve no manage.py shell.

A lista tem uma pessoa por linha, com usuário e nome, separados por vírgula, ponto e vírgula
ou tabulação. Linhas em branco e as que começam com # são puladas, e um cabeçalho
"usuario,nome" também. Nenhum e-mail é guardado: o link vai para o aluno por fora do app.

    docker compose exec -T web python manage.py criar_turma < alunos.csv

O endereço do link vem de AT_HOSTS e AT_HTTPS; --endereco só é preciso se AT_HOSTS tiver só
localhost. A saída padrão traz só a tabela usuario;nome;link; o resumo vai para a saída de
erro. Os links valem uma vez e vencem em AT_LINK_SENHA_HORAS (72 por padrão)."""

import csv
import sys

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from tracker import turma
from tracker.recursos import ligado


class Command(BaseCommand):
    help = "Cria as contas da turma a partir de uma lista e imprime os links de criar senha."

    def add_arguments(self, parser):
        parser.add_argument("arquivo", nargs="?", default="-",
                            help="lista usuario,nome (padrão: a entrada padrão)")
        parser.add_argument("--endereco",
                            help="endereço que os alunos usam (padrão: o de AT_HOSTS)")
        parser.add_argument("--links-de-novo", action="store_true",
                            help="gera link novo para quem já tem conta e ainda não criou a senha")
        parser.add_argument("--simular", action="store_true",
                            help="mostra o que seria feito, sem criar conta nem gerar link")

    def handle(self, arquivo, endereco, links_de_novo, simular, **_):
        if not ligado("login"):
            raise CommandError("Este Cotidia não tem login (versão desktop): não há turma a criar.")
        try:
            base = turma.conferir_endereco(endereco)
            pessoas = turma.conferir_lista(turma.ler_lista(self._ler(arquivo)))
            r = turma.criar(pessoas, base, links_de_novo, simular)
        except turma.ErroDeTurma as e:
            raise CommandError(str(e)) from e
        if base.startswith("http://") and "://localhost" not in base and "://127." not in base:
            self.stderr.write("Aviso: endereço sem https; o link passa às claras pela rede.")
        if r.links:
            escritor = csv.writer(self.stdout, delimiter=";", lineterminator="\n")
            escritor.writerow(["usuario", "nome", "link"])
            escritor.writerows(r.links)
        self._resumo(r, base, simular)

    def _ler(self, arquivo: str) -> str:
        if arquivo == "-":
            return sys.stdin.read()
        try:
            with open(arquivo, encoding="utf-8-sig") as f:
                return f.read()
        except OSError as e:
            raise CommandError(f"Não consegui ler {arquivo}: {e.strerror}.") from e

    def _resumo(self, r, base, simular):
        verbo = "seriam criadas" if simular else "criadas"
        linhas = [f"{len(r.criadas)} conta(s) {verbo}, com links para {base}."]
        if r.novos_links:
            linhas.append(f"{len(r.novos_links)} link(s) novo(s) para quem ainda não criou "
                          "a senha.")
        if r.sem_link:
            linhas.append("Sem link: " + ", ".join(r.sem_link) + ".")
        if not simular and r.links:
            horas = settings.PASSWORD_RESET_TIMEOUT // 3600
            linhas.append(f"Cada link vale uma vez e vence em {horas} horas. Mande cada um só "
                          "para a pessoa dele e não guarde a lista depois de enviar.")
        if simular:
            linhas.append("Simulação: nada foi criado e nenhum link foi gerado.")
        self.stderr.write("\n".join(linhas))
