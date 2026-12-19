"""Contas da turma em lote, com o link de criar senha de cada aluno (ADR 0124).

Pelo comando (`manage.py criar_turma < alunos.csv`) ou direto no `manage.py shell`:

    >>> from tracker.turma import aluno, turma
    >>> aluno("ana.silva", "Ana Silva")
    'https://cotidia.exemplo/senha/nova/#MQ.…'
    >>> turma('''
    ... ana.silva,Ana Silva
    ... bruno.costa,Bruno Costa
    ... ''')

O endereço do link vem do servidor: o primeiro nome de AT_HOSTS que não seja localhost, com
https quando AT_HTTPS=1. Só é preciso dizer o endereço quando não há nenhum assim.
Nenhum e-mail é guardado: o link vai para o aluno por fora do app."""

import csv
import io
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse

from . import senha

CABECALHOS = {"usuario", "usuário", "username", "login"}
_LOCAIS = {"localhost", "127.0.0.1", "::1", "[::1]", "*", ""}


class ErroDeTurma(ValueError):
    """Lista ou endereço que não dá para usar; nada foi criado."""


def endereco_padrao() -> str:
    """O endereço que os alunos usam, tirado de AT_HOSTS e AT_HTTPS."""
    for host in settings.ALLOWED_HOSTS:
        host = host.strip().lstrip(".")
        if host not in _LOCAIS:
            esquema = "https" if settings.SESSION_COOKIE_SECURE else "http"
            return f"{esquema}://{host}"
    raise ErroDeTurma("AT_HOSTS só tem localhost: diga o endereço que os alunos usam, "
                      "como https://cotidia.exemplo.")


def conferir_endereco(endereco: str | None) -> str:
    if not endereco:
        return endereco_padrao()
    partes = urlsplit(endereco.strip())
    if partes.scheme not in ("http", "https") or not partes.hostname:
        raise ErroDeTurma("Use o endereço completo, como https://cotidia.exemplo.")
    hosts = [h.strip() for h in settings.ALLOWED_HOSTS]
    if "*" not in hosts and partes.hostname not in hosts:
        raise ErroDeTurma(f"{partes.hostname} não está em AT_HOSTS; os alunos não abririam o link.")
    return f"{partes.scheme}://{partes.netloc}"


def ler_lista(texto: str) -> list[tuple[int, str, str]]:
    """(número da linha, usuário, nome) de cada pessoa: vírgula, ponto e vírgula ou tabulação."""
    linhas = [(n, t) for n, t in enumerate(texto.splitlines(), 1)
              if t.strip() and not t.lstrip().startswith("#")]
    if not linhas:
        return []
    try:
        dialeto = csv.Sniffer().sniff("\n".join(t for _, t in linhas[:20]), delimiters=",;\t")
    except csv.Error:
        dialeto = csv.excel
    pessoas = []
    for n, linha in linhas:
        campos = [c.strip() for c in next(csv.reader(io.StringIO(linha), dialeto), [])]
        if not pessoas and campos and campos[0].lower() in CABECALHOS:
            continue
        pessoas.append((n, campos[0] if campos else "", campos[1] if len(campos) > 1 else ""))
    return pessoas


def conferir_lista(linhas) -> list[tuple[str, str]]:
    """A lista inteira, ou ErroDeTurma com todos os problemas (nada é criado)."""
    validar = get_user_model().username_validator
    problemas, vistos, pessoas = [], {}, []
    for n, usuario, nome in linhas:
        if not usuario:
            problemas.append(f"linha {n}: falta o usuário")
            continue
        if len(usuario) > 150:
            problemas.append(f"linha {n}: usuário com mais de 150 caracteres")
            continue
        try:
            validar(usuario)
        except ValidationError:
            problemas.append(f"linha {n}: {usuario!r} só pode ter letras, números e @ . + - _")
            continue
        chave = usuario.lower()
        if chave in vistos:
            problemas.append(f"linha {n}: {usuario} repete a linha {vistos[chave]}")
            continue
        vistos[chave] = n
        pessoas.append((usuario, nome))
    if problemas:
        raise ErroDeTurma("Nada foi criado. Corrija a lista:\n  " + "\n  ".join(problemas))
    if not pessoas:
        raise ErroDeTurma("A lista está vazia.")
    return pessoas


@dataclass
class Resultado:
    links: list[tuple[str, str, str]] = field(default_factory=list)  # usuário, nome, link
    criadas: list[str] = field(default_factory=list)
    novos_links: list[str] = field(default_factory=list)
    sem_link: list[str] = field(default_factory=list)


def link(base: str, conta) -> str:
    return base + reverse("nova_senha") + "#" + senha.codigo_para(conta)


def criar(pessoas, endereco: str | None = None, links_de_novo=False, simular=False) -> Resultado:
    """Cria as contas que faltam e gera os links. Contas existentes não mudam."""
    base = conferir_endereco(endereco)
    User = get_user_model()
    r = Resultado()
    with transaction.atomic():
        for usuario, nome in pessoas:
            conta = User._default_manager.filter(username__iexact=usuario).first()
            if conta is None:
                r.criadas.append(usuario)
                if not simular:
                    conta = User._default_manager.create_user(
                        username=usuario, password=None, first_name=nome[:150])
                    r.links.append((conta.get_username(), conta.first_name, link(base, conta)))
            elif conta.is_staff:
                r.sem_link.append(f"{conta.get_username()} (equipe)")
            elif conta.has_usable_password():
                r.sem_link.append(f"{conta.get_username()} (já criou a senha)")
            elif not conta.is_active:
                r.sem_link.append(f"{conta.get_username()} (desativada)")
            elif links_de_novo:
                r.novos_links.append(conta.get_username())
                if not simular:
                    r.links.append((conta.get_username(), conta.first_name, link(base, conta)))
            else:
                r.sem_link.append(f"{conta.get_username()} (já existe; use --links-de-novo)")
    return r


# --- Atalhos para o manage.py shell -----------------------------------------------------


def aluno(usuario: str, nome: str = "", endereco: str | None = None) -> str:
    """Cria a conta (se faltar) e devolve o link de criar senha. Para quem já tem conta e
    ainda não criou a senha, devolve um link novo."""
    pessoas = conferir_lista([(1, usuario.strip(), nome.strip())])
    r = criar(pessoas, endereco, links_de_novo=True)
    if not r.links:
        raise ErroDeTurma("Sem link: " + r.sem_link[0] + ".")
    return r.links[0][2]


def turma(lista, endereco: str | None = None) -> list[tuple[str, str, str]]:
    """Uma lista de (usuário, nome) ou um texto usuario,nome por linha. Imprime e devolve
    (usuário, nome, link) de quem ganhou link; quem ainda não criou a senha ganha link novo."""
    if isinstance(lista, str):
        linhas = ler_lista(lista)
    else:
        linhas = [(n, *(list(p) + [""])[:2]) for n, p in enumerate(lista, 1)]
    r = criar(conferir_lista(linhas), endereco, links_de_novo=True)
    for usuario, nome, endereco_do_link in r.links:
        print(f"{usuario};{nome};{endereco_do_link}")
    if r.sem_link:
        print("Sem link: " + ", ".join(r.sem_link) + ".")
    return r.links
