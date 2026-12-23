"""Consultas: a ligação de estudo entre itens (ADR 0128).

Estudando um item (a obra que a pessoa produz, ou um livro que lê), ela foi consultar outro
item da própria Biblioteca ou um link solto. A ligação é só dela: as duas pontas são registros
dela, e toda consulta aqui filtra pelo usuário. Nada disto aparece para outras pessoas.
"""

from dataclasses import dataclass
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import IntegrityError, transaction

from . import servicos
from .models import Consulta, Registro, Status

MAX_POR_ITEM = 200
MAX_NOTA = 300
MAX_TITULO = 300
MAX_BUSCA = 10


class NaoPode(Exception):
    """A ação não vale: dado inválido, limite atingido ou objeto que não é da pessoa."""


@dataclass
class Bloco:
    feitas: list  # Consulta, partindo deste item: "Consultei"
    recebidas: list  # Consulta, chegando a este item: "Consultado ao estudar"

    @property
    def vazio(self) -> bool:
        return not self.feitas and not self.recebidas


def _minha(usuario, consulta_id: int) -> Consulta:
    try:
        return Consulta.objects.select_related("de", "para").get(pk=consulta_id, usuario=usuario)
    except Consulta.DoesNotExist:
        raise NaoPode("Consulta não encontrada.") from None


def _meu_registro(usuario, registro_id: int) -> Registro:
    try:
        return servicos.meu_registro(usuario, registro_id)
    except servicos.NaoEncontrado:
        raise NaoPode("Item não encontrado.") from None


def bloco(usuario, registro: Registro) -> Bloco:
    base = Consulta.objects.filter(usuario=usuario).select_related("de__item", "para__item")
    return Bloco(
        feitas=list(base.filter(de=registro)),
        recebidas=list(base.filter(para=registro)),
    )


def candidatos(usuario, registro: Registro, busca: str) -> list[Registro]:
    """Itens da própria Biblioteca pelo título, menos o próprio e os já ligados a partir dele."""
    busca = busca.strip()[:200]
    if not busca:
        return []
    ja = Consulta.objects.filter(usuario=usuario, de=registro, para__isnull=False).values("para")
    return list(
        Registro.objects.filter(usuario=usuario, item__titulo__icontains=busca)
        .exclude(pk=registro.pk).exclude(pk__in=ja)
        .select_related("item").order_by("-atualizado_em")[:MAX_BUSCA]
    )


def _limite(usuario, registro: Registro) -> None:
    if Consulta.objects.filter(usuario=usuario, de=registro).count() >= MAX_POR_ITEM:
        raise NaoPode(f"Este item já tem {MAX_POR_ITEM} consultas ligadas.")


def ligar(usuario, de_id: int, para_id: int, nota: str = "") -> Consulta:
    de = _meu_registro(usuario, de_id)
    para = _meu_registro(usuario, para_id)
    if de.pk == para.pk:
        raise NaoPode("Um item não consulta a si mesmo.")
    _limite(usuario, de)
    try:
        with transaction.atomic():
            return Consulta.objects.create(usuario=usuario, de=de, para=para,
                                           nota=nota.strip()[:MAX_NOTA])
    except IntegrityError:
        raise NaoPode("Este item já está ligado.") from None


def _url_valida(url: str) -> str:
    url = url.strip()[:1000]
    if url and "://" not in url:
        url = "https://" + url
    try:
        URLValidator(schemes=["http", "https"])(url)
    except ValidationError:
        raise NaoPode("Endereço inválido. Use um link que comece com https://.") from None
    return url


def guardar_link(usuario, de_id: int, url: str, titulo: str = "", nota: str = "") -> Consulta:
    """Um link solto: não entra na Biblioteca nem no catálogo."""
    de = _meu_registro(usuario, de_id)
    url = _url_valida(url)
    titulo = titulo.strip()[:MAX_TITULO] or urlsplit(url).hostname or url
    _limite(usuario, de)
    return Consulta.objects.create(usuario=usuario, de=de, url=url, titulo=titulo,
                                   nota=nota.strip()[:MAX_NOTA])


def mudar_nota(usuario, consulta_id: int, nota: str) -> Consulta:
    c = _minha(usuario, consulta_id)
    c.nota = nota.strip()[:MAX_NOTA]
    c.save(update_fields=["nota"])
    return c


def desligar(usuario, consulta_id: int) -> Consulta:
    c = _minha(usuario, consulta_id)
    c.delete()
    return c


def por_na_biblioteca(usuario, consulta_id: int) -> Consulta:
    """O link solto vira item da Biblioteca ("Quero fazer"); a ligação passa para ele."""
    c = _minha(usuario, consulta_id)
    if not c.link_solto:
        raise NaoPode("Este item já está na sua Biblioteca.")
    try:
        registro, _ = servicos.adicionar(usuario, c.url, titulo=c.titulo,
                                         status=Status.QUERO_ESTUDAR)
    except servicos.Invalido as e:
        raise NaoPode(str(e)) from None
    if registro.pk == c.de_id:
        raise NaoPode("Este link é o próprio item.")
    ja = Consulta.objects.filter(usuario=usuario, de_id=c.de_id, para=registro).first()
    if ja:  # o item já estava ligado: fica a ligação que existia, com a nota se faltava
        if c.nota and not ja.nota:
            ja.nota = c.nota
            ja.save(update_fields=["nota"])
        c.delete()
        return ja
    c.para, c.url, c.titulo = registro, "", ""
    c.save(update_fields=["para", "url", "titulo"])
    return c
