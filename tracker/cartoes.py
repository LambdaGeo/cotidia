"""Cartões: o que se aprendeu (ADR 0027). Sempre da própria pessoa."""

from __future__ import annotations

from dataclasses import dataclass

from django.db.models import Q, QuerySet

from .models import Cartao, Topico
from .servicos import Invalido, NaoEncontrado, meu_registro


@dataclass
class Resultado:
    cartao: Cartao
    criado: bool


def _chave(frente: str) -> str:
    return " ".join(frente.lower().split())[:500]


def _topicos(cartao: Cartao, nomes: list[str] | None) -> None:
    if nomes is None:
        return
    limpos = sorted({n.strip().lower()[:80] for n in nomes if n.strip()})
    cartao.topicos.set([Topico.objects.get_or_create(nome=n)[0] for n in limpos])


def meu_cartao(usuario, cartao_id: int) -> Cartao:
    try:
        return Cartao.objects.select_related("registro__item").get(id=cartao_id,
                                                                    usuario=usuario)
    except Cartao.DoesNotExist:
        raise NaoEncontrado("cartão não encontrado") from None


def guardar(usuario, frente: str, verso: str = "", exemplo: str = "", *,
            registro_id: int | None = None, referencia: str = "",
            topicos: list[str] | None = None) -> Resultado:
    """Cria o cartão; se a mesma frente já existe, devolve o existente (sem mexer nele)."""
    frente = frente.strip()
    if not frente:
        raise Invalido("escreva a frente do cartão (a expressão, o termo, o trecho)")
    if len(frente) > 500:
        raise Invalido("a frente passa de 500 caracteres; ponha o resto no significado")
    existente = Cartao.objects.filter(usuario=usuario, chave=_chave(frente)).first()
    if existente:
        return Resultado(existente, False)
    registro = meu_registro(usuario, registro_id) if registro_id else None
    c = Cartao.objects.create(usuario=usuario, registro=registro, frente=frente,
                              verso=verso.strip()[:5000], exemplo=exemplo.strip()[:5000],
                              referencia=referencia.strip()[:100])
    _topicos(c, topicos)
    return Resultado(c, True)


def editar(usuario, cartao_id: int, *, frente: str, verso: str = "", exemplo: str = "",
           registro_id: int | None = None, referencia: str = "",
           topicos: list[str] | None = None) -> Cartao:
    c = meu_cartao(usuario, cartao_id)
    frente = frente.strip()
    if not frente:
        raise Invalido("a frente não pode ficar vazia")
    outro = Cartao.objects.filter(usuario=usuario, chave=_chave(frente)).exclude(id=c.id)
    if outro.exists():
        raise Invalido("você já tem outro cartão com essa frente")
    c.frente, c.verso, c.exemplo = frente[:500], verso.strip()[:5000], exemplo.strip()[:5000]
    c.referencia = referencia.strip()[:100]
    c.registro = meu_registro(usuario, registro_id) if registro_id else None
    c.save()
    _topicos(c, topicos)
    return c


def remover(usuario, cartao_id: int) -> None:
    meu_cartao(usuario, cartao_id).delete()


def listar(usuario, texto: str = "", registro_id: int | None = None,
           topico: str = "") -> QuerySet[Cartao]:
    qs = (Cartao.objects.filter(usuario=usuario)
          .select_related("registro__item").prefetch_related("topicos"))
    if texto.strip():
        t = texto.strip()
        qs = qs.filter(Q(frente__icontains=t) | Q(verso__icontains=t) | Q(exemplo__icontains=t))
    if registro_id:
        qs = qs.filter(registro_id=registro_id)
    if topico:
        qs = qs.filter(topicos__nome=topico)
    return qs


RODADA = 20


def para_revisar(usuario, texto: str = "", registro_id: int | None = None, topico: str = "",
                 quantos: int = RODADA) -> list[Cartao]:
    """Uma rodada de revisão: primeiro os nunca revisados, depois os vistos há mais tempo."""
    from django.db.models import F

    qs = listar(usuario, texto, registro_id, topico).order_by(
        F("revisado_em").asc(nulls_first=True), "criado_em")
    return list(qs[:quantos])


def marcar_revisados(usuario, ids) -> int:
    """Marca como revisados agora; ignora ids que não são da pessoa."""
    from django.utils import timezone

    ids = [int(i) for i in ids if str(i).isdigit()][:500]
    return Cartao.objects.filter(usuario=usuario, id__in=ids).update(revisado_em=timezone.now())


def _campo_anki(texto: str) -> str:
    """Uma célula do arquivo: sem tabulação nem quebra crua; HTML escapado."""
    from html import escape

    return escape(texto.replace("\t", " ")).replace("\r", "").replace("\n", "<br>")


def para_anki(cartoes) -> str:
    """Texto separado por tabulação que o Anki importa (Arquivo → Importar): frente,
    verso (significado, exemplo em itálico e a origem) e etiquetas."""
    linhas = ["#separator:tab", "#html:true", "#tags column:3"]
    for c in cartoes:
        verso = _campo_anki(c.verso)
        if c.exemplo:
            verso += ("<br><br>" if verso else "") + f"<i>{_campo_anki(c.exemplo)}</i>"
        origem = c.registro.item.titulo if c.registro else ""
        if origem or c.referencia:
            detalhe = " · ".join(x for x in (origem, c.referencia) if x)
            verso += ("<br><br>" if verso else "") + f"<small>{_campo_anki(detalhe)}</small>"
        etiquetas = " ".join(t.nome.replace(" ", "_") for t in c.topicos.all())
        linhas.append(f"{_campo_anki(c.frente)}\t{verso}\t{etiquetas}")
    return "\n".join(linhas) + "\n"
