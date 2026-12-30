"""Cartões: o que se aprendeu (ADR 0027). Sempre da própria pessoa."""

from __future__ import annotations

from dataclasses import dataclass

from django.db.models import Q, QuerySet

from .colecoes import minha_colecao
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
        return Cartao.objects.select_related("registro__item", "colecao").get(id=cartao_id,
                                                                    usuario=usuario)
    except Cartao.DoesNotExist:
        raise NaoEncontrado("cartão não encontrado") from None


def guardar(usuario, frente: str, verso: str = "", exemplo: str = "", *,
            registro_id: int | None = None, referencia: str = "",
            topicos: list[str] | None = None, colecao_id: int | None = None) -> Resultado:
    """Cria o cartão; se a mesma frente já existe, devolve o existente (sem mexer nele)."""
    frente = frente.strip()
    if not frente:
        raise Invalido("escreva a frente do cartão (a pergunta, o termo, a expressão, o trecho)")
    if len(frente) > 500:
        raise Invalido("a frente passa de 500 caracteres; ponha o resto na resposta ou no contexto")
    colecao = minha_colecao(usuario, colecao_id) if colecao_id else None
    existente = Cartao.objects.filter(usuario=usuario, chave=_chave(frente)).first()
    if existente:
        return Resultado(existente, False)
    registro = meu_registro(usuario, registro_id) if registro_id else None
    c = Cartao.objects.create(usuario=usuario, registro=registro, colecao=colecao, frente=frente,
                              verso=verso.strip()[:5000], exemplo=exemplo.strip()[:5000],
                              referencia=referencia.strip()[:100])
    if not topicos and registro is not None:
        # Sem tópico informado, herda os do item (ADR 0049): o cartão cai no grupo certo.
        topicos = [t.nome for t in registro.topicos.all()]
    _topicos(c, topicos)
    return Resultado(c, True)


_MANTER = object()


def editar(usuario, cartao_id: int, *, frente: str, verso: str = "", exemplo: str = "",
           registro_id: int | None = None, referencia: str = "",
           topicos: list[str] | None = None, colecao_id=_MANTER) -> Cartao:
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
    if colecao_id is not _MANTER:
        c.colecao = minha_colecao(usuario, colecao_id) if colecao_id else None
    c.save()
    _topicos(c, topicos)
    return c


def por_topico_em_varios(usuario, ids: list[int], nome: str) -> int:
    """Acrescenta um tópico a vários cartões (sem tirar os que já têm). ADR 0060."""
    nome = nome.strip().lower()[:80]
    if not nome:
        raise Invalido("escreva o tópico")
    topico = Topico.objects.get_or_create(nome=nome)[0]
    meus = list(Cartao.objects.filter(usuario=usuario, id__in=ids))
    for c in meus:
        c.topicos.add(topico)
    return len(meus)


def remover(usuario, cartao_id: int) -> None:
    meu_cartao(usuario, cartao_id).delete()


def listar(usuario, texto: str = "", registro_id: int | None = None,
           topico: str = "", colecao_id: int | None = None) -> QuerySet[Cartao]:
    qs = (Cartao.objects.filter(usuario=usuario)
          .select_related("registro__item", "colecao").prefetch_related("topicos"))
    if texto.strip():
        t = texto.strip()
        qs = qs.filter(Q(frente__icontains=t) | Q(verso__icontains=t) | Q(exemplo__icontains=t))
    if registro_id == SEM:
        qs = qs.filter(registro__isnull=True)
    elif registro_id:
        qs = qs.filter(registro_id=registro_id)
    if colecao_id == SEM:
        qs = qs.filter(colecao__isnull=True)
    elif colecao_id:
        qs = qs.filter(colecao_id=colecao_id, colecao__usuario=usuario)
    if topico == SEM_TOPICO:
        qs = qs.filter(topicos__isnull=True)
    elif topico:
        qs = qs.filter(topicos__nome=topico)
    return qs


# Filtros especiais: cartões sem fonte (item) e sem tópico (ADR 0049).
SEM = -1
SEM_TOPICO = "-"


@dataclass
class Grupo:
    rotulo: str
    filtro: str  # querystring: "topico=inglês", "item=12", "topico=-"
    total: int = 0
    hoje: int = 0


def grupos(usuario, por: str = "topico") -> list[Grupo]:
    """Os cartões agrupados por tópico ou por fonte (item), com quantos vencem hoje.
    Um cartão com dois tópicos conta nos dois grupos."""
    from urllib.parse import urlencode

    hoje = _hoje()
    grupos: dict[str, Grupo] = {}
    sem = None
    for c in listar(usuario):
        vence = c.proxima_revisao is None or c.proxima_revisao <= hoje
        if por == "fonte":
            chaves = ([(c.registro.item.titulo, urlencode({"item": c.registro_id}))]
                      if c.registro_id else [])
        elif por == "colecao":
            chaves = ([(c.colecao.nome, urlencode({"colecao": c.colecao_id}))]
                      if c.colecao_id and c.colecao.usuario_id == usuario.id else [])
        else:
            chaves = [(t.nome, urlencode({"topico": t.nome})) for t in c.topicos.all()]
        if not chaves:
            rotulo, filtro = {
                "fonte": ("sem fonte", f"item={SEM}"),
                "colecao": ("sem coleção", f"colecao={SEM}"),
            }.get(por, ("sem tópico", f"topico={SEM_TOPICO}"))
            sem = sem or Grupo(rotulo, filtro)
            sem.total += 1
            sem.hoje += vence
        for rotulo, filtro in chaves:
            g = grupos.setdefault(filtro, Grupo(rotulo, filtro))
            g.total += 1
            g.hoje += vence
    ordem = sorted(grupos.values(), key=lambda g: (-g.total, g.rotulo.lower()))
    return ordem + ([sem] if sem else [])


RODADA = 20
# Caixas de Leitner: depois de N acertos seguidos, o cartão volta em INTERVALOS[N-1] dias.
# "Não sabia" volta à caixa 0 e o cartão aparece de novo hoje.
INTERVALOS = (1, 3, 7, 16, 35, 60)


def _hoje():
    from django.utils import timezone

    return timezone.localdate()


def para_hoje(usuario, texto: str = "", registro_id: int | None = None, topico: str = "",
              colecao_id: int | None = None):
    """Cartões que vencem hoje (ou antes) e os nunca revisados."""
    return listar(usuario, texto, registro_id, topico, colecao_id).filter(
        Q(proxima_revisao__isnull=True) | Q(proxima_revisao__lte=_hoje()))


def para_revisar(usuario, texto: str = "", registro_id: int | None = None, topico: str = "",
                 quantos: int = RODADA, todos: bool = False,
                 colecao_id: int | None = None) -> list[Cartao]:
    """Uma rodada: primeiro os atrasados (o mais atrasado antes), depois os novos.
    Com `todos`, ignora o calendário e pega os que vencem mais cedo."""
    from django.db.models import F

    qs = (listar(usuario, texto, registro_id, topico, colecao_id) if todos
          else para_hoje(usuario, texto, registro_id, topico, colecao_id))
    qs = qs.order_by(F("proxima_revisao").asc(nulls_last=True), "criado_em")
    return list(qs[:quantos])


def responder(usuario, cartao_id: int, sabia: bool, quando=None) -> Cartao:
    """Registra a resposta e agenda a próxima revisão (Leitner).

    `quando` é a hora em que a pessoa respondeu, para respostas guardadas sem rede e enviadas
    depois (ADR 0133): a agenda conta a partir daquele dia. Uma resposta mais velha que o
    último registro do cartão (dada em outro aparelho depois, ou a mesma resposta enviada de
    novo) não muda nada; o cartão volta com `ignorada = True`."""
    from datetime import timedelta

    from django.utils import timezone

    c = meu_cartao(usuario, cartao_id)
    c.ignorada = False
    if quando is not None and c.revisado_em is not None and quando <= c.revisado_em:
        c.ignorada = True
        return c
    quando = quando or timezone.now()
    hoje = timezone.localdate(quando)
    if sabia:
        c.caixa = min(c.caixa + 1, len(INTERVALOS))
        c.proxima_revisao = hoje + timedelta(days=INTERVALOS[c.caixa - 1])
    else:
        c.caixa, c.proxima_revisao = 0, hoje
    c.revisado_em = quando
    Cartao.objects.filter(pk=c.pk).update(caixa=c.caixa, proxima_revisao=c.proxima_revisao,
                                          revisado_em=c.revisado_em)
    return c


def html(texto: str) -> str:
    """Markdown leve do cartão -> HTML sanitizado (o mesmo das notas, ADR 0020 e 0079)."""
    from .markdown import renderizar

    return str(renderizar(texto)) if texto else ""


def _campo_anki(texto: str) -> str:
    """Uma célula do arquivo: HTML sanitizado do Markdown, sem tabulação nem quebra crua."""
    h = html(texto.replace("\t", " ")).replace("\r", "").replace("\n", "")
    # um parágrafo só vira texto simples (no Anki, <p> sobra margem)
    if h.startswith("<p>") and h.endswith("</p>") and h.count("<p>") == 1:
        h = h[3:-4]
    return h


def para_anki(cartoes) -> str:
    """Texto separado por tabulação que o Anki importa (Arquivo → Importar): frente,
    verso (resposta, contexto em itálico e a origem) e etiquetas."""
    linhas = ["#separator:tab", "#html:true", "#tags column:3"]
    for c in cartoes:
        verso = _campo_anki(c.verso)
        if c.exemplo:
            verso += f"<div><i>{_campo_anki(c.exemplo)}</i></div>"
        origem = c.registro.item.titulo if c.registro else ""
        if origem or c.referencia:
            detalhe = " · ".join(x for x in (origem, c.referencia) if x)
            verso += f"<div><small>{_campo_anki(detalhe)}</small></div>"
        etiquetas = " ".join(t.nome.replace(" ", "_") for t in c.topicos.all())
        linhas.append(f"{_campo_anki(c.frente)}\t{verso}\t{etiquetas}")
    return "\n".join(linhas) + "\n"
