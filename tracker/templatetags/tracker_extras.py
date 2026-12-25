from django import template
from django.utils.html import format_html

from ..estudo import horas as _horas

register = template.Library()


@register.filter
def horas(minutos):
    """Minutos em texto curto: 125 -> '2h05'."""
    return _horas(int(minutos or 0))


@register.filter
def dia_da_semana(n):
    """1 -> "segunda" ... 7 -> "domingo" (para leitores de tela)."""
    nomes = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
    return nomes[int(n) - 1] if 1 <= int(n) <= 7 else ""


@register.filter
def de(dicionario, chave):
    """Lê um dicionário no template: {{ tempos|de:r.id }}."""
    return (dicionario or {}).get(chave, 0)


@register.simple_tag(takes_context=True)
def com(context, **mudancas):
    """A URL atual com alguns parâmetros trocados: {% com visao='tabela' %}.
    Valor vazio remove o parâmetro."""
    params = context["request"].GET.copy()
    for chave, valor in mudancas.items():
        if valor in ("", None):
            params.pop(chave, None)
        else:
            params[chave] = valor
    return "?" + params.urlencode() if params else "?"


@register.simple_tag(takes_context=True)
def alterna(context, chave, valor):
    """A URL atual com `valor` marcado ou desmarcado no filtro múltiplo `chave` (ADR 0130):
    {% alterna 'tipo' 'livro' %}. Mantém os outros valores e lembra o filtro (f=1)."""
    params = context["request"].GET.copy()
    valores = [v for v in params.getlist(chave) if v]
    valores = [v for v in valores if v != valor] if valor in valores else [*valores, valor]
    params.setlist(chave, valores)
    params["f"] = "1"
    return "?" + params.urlencode()


@register.inclusion_tag("tracker/_cabecalho_ordem.html", takes_context=True)
def coluna(context, campo, rotulo, recentes_primeiro=False):
    """Cabeçalho de tabela que alterna a ordenação asc/desc por `campo`. Datas começam
    pelas mais recentes (recentes_primeiro). Sem ordenação ativa, mostra ↕ para indicar
    que dá para tocar."""
    atual = context["request"].GET.get("ordem", "")
    if atual == campo:
        proxima = f"-{campo}"
    elif atual == f"-{campo}":
        proxima = campo
    else:
        proxima = f"-{campo}" if recentes_primeiro else campo
    seta = "▲" if atual == campo else "▼" if atual == f"-{campo}" else "↕"
    ordem_aria = ("ascending" if atual == campo else "descending" if atual == f"-{campo}"
                  else "")
    return {"request": context["request"], "proxima": proxima, "rotulo": rotulo, "seta": seta,
            "ativa": bool(ordem_aria), "aria": ordem_aria}


@register.filter
def markdown(texto):
    """Nota em Markdown -> HTML sanitizado (ADR 0020)."""
    from ..markdown import renderizar

    return renderizar(texto)


@register.filter
def resumo(texto, limite=160):
    """Nota em Markdown -> texto puro curto, para cartões e listas."""
    from ..markdown import resumo as _resumo

    return _resumo(texto, int(limite))


@register.filter
def resumo_da_nota(nota) -> str:
    """O resumo ("Resumo: …") de uma sessão, se houver (ADR 0068)."""
    from ..diario import resumo_da_nota as _r

    return _r(nota)


@register.filter
def quantidade(n, registro) -> str:
    """{{ 60|quantidade:registro }} → '60 páginas' ou '60%' (e-book)."""
    return registro.quantidade(n)


@register.filter
def quando(dia):
    """hoje, ontem, há 3 dias, ou 12/11."""
    from django.utils import timezone

    if not dia:
        return ""
    dias = (timezone.localdate() - dia).days
    if dias <= 0:
        return "hoje"
    if dias == 1:
        return "ontem"
    if dias < 7:
        return f"há {dias} dias"
    return dia.strftime("%d/%m")


# Capas geradas (estante): dez tons fechados e sóbrios derivados da paleta LambdaGeo
# (azul-noite, petróleo, ciano, verdes) mais alguns quentes para variar a estante. Todos
# com contraste de pelo menos 5,9:1 para texto branco (WCAG AA). ADR 0048 e 0082.
CORES_CAPA = ("#0c3b78", "#0d5c63", "#006e7a", "#2e6b3f", "#56652a",
              "#8a5a0f", "#8c3b2b", "#5a3a6e", "#3d4b5c", "#6b2f4a")


@register.filter
def cor_capa(titulo) -> str:
    """Cor estável para um título: o mesmo livro tem sempre a mesma capa."""
    import hashlib

    h = int(hashlib.md5(str(titulo).encode(), usedforsecurity=False).hexdigest()[:8], 16)
    return CORES_CAPA[h % len(CORES_CAPA)]


# Forma da lombada pelo tipo (ADR 0102): livro e tese ficam encadernados (sem classe).
_FORMAS = {"artigo": "folha", "capitulo": "folha", "documentacao": "folha",
           "video": "estojo", "palestra": "estojo", "podcast": "estojo", "curso": "estojo",
           "pratica": "espiral", "repositorio": "espiral", "outro": "simples"}


@register.filter
def forma_lombada(item) -> str:
    """Classe CSS da forma da lombada ("forma-folha"...), vazia para livro e tese."""
    forma = _FORMAS.get(getattr(item, "tipo", ""))
    return f"forma-{forma}" if forma else ""


@register.filter
def cor_lombada(item) -> str:
    """A cor da lombada: a tirada da capa oficial, senão a gerada pelo título (ADR 0100)."""
    return getattr(item, "cor_capa", "") or cor_capa(getattr(item, "titulo", item))


_ICONES = {"livro": "📖", "artigo": "📄", "pratica": "🔁", "curso": "🎓", "video": "▶",
           "podcast": "🎧", "palestra": "🎤", "capitulo": "📑", "tese": "🎓",
           "documentacao": "📘", "repositorio": "⌨"}


@register.filter
def icone_tipo(tipo) -> str:
    return _ICONES.get(tipo, "•")


@register.filter
def linhas(texto) -> int:
    """Quantas linhas não vazias tem um texto (resumo das anotações da sessão)."""
    return sum(1 for linha in str(texto or "").splitlines() if linha.strip())


@register.filter
def mmss(segundos) -> str:
    s = int(segundos or 0)
    return f"{s // 60}:{s % 60:02d}"


@register.filter
def pausa_restante(cronometro) -> int:
    """Segundos que faltam na pausa do modo foco (5 min a partir de quando pausou)."""
    from django.utils import timezone

    from ..estudo import FOCO_PAUSA

    if not cronometro.pausado_em:
        return 0
    passou = (timezone.now() - cronometro.pausado_em).total_seconds()
    return max(int(FOCO_PAUSA * 60 - passou), 0)


@register.filter
def letra_semana(dia) -> str:
    """Inicial do dia da semana (seg = S … dom = D)."""
    return "STQQSSD"[dia.weekday()] if dia else ""


@register.filter
def dominio(url) -> str:
    """O site de um link, sem "www.": https://www.duolingo.com/learn → duolingo.com."""
    from urllib.parse import urlparse

    host = urlparse(str(url or "")).hostname or ""
    return host.removeprefix("www.")


_ABREV_UNIDADE = {"páginas": "p.", "capítulos": "cap.", "seções": "seç.", "aulas": "aula",
                  "minutos": "min", "posições": "pos.", "%": "%"}


@register.filter
def ref_curta(registro, posicao) -> str:
    """Referência de um trecho: só página ou capítulo, e só acima de zero (ADR 0065).
    Porcentagem, seções e afins dizem onde a sessão começou, não onde está a frase."""
    u = _ABREV_UNIDADE.get(registro.unidade)
    try:
        n = int(posicao)
    except (TypeError, ValueError):
        return ""
    return f"{u} {n}" if u in ("p.", "cap.") and n > 0 else ""


@register.filter
def pares(texto) -> list[tuple[str, str]]:
    """"a:b,c:d" -> [("a", "b"), ("c", "d")] (listas fixas em templates)."""
    return [tuple(p.split(":", 1)) for p in str(texto).split(",") if ":" in p]


@register.filter
def chave(dicionario, k):
    return (dicionario or {}).get(k)


@register.filter
def fim_sessao(sessao):
    """Hora em que a sessão terminou (início + minutos), no fuso local."""
    from datetime import timedelta

    from django.utils import timezone

    return timezone.localtime(sessao.inicio) + timedelta(minutes=sessao.minutos)


@register.filter
def feitos_hoje(do_dia):
    """Quantos hábitos da lista de hoje já foram feitos."""
    return sum(1 for d in do_dia if d.feito)


@register.simple_tag(takes_context=True)
def topicos_sugeridos(context, registro=None):
    """Tópicos já usados pela pessoa logada, os do contexto do item primeiro."""
    from tracker import servicos

    request = context.get("request")
    usuario = getattr(request, "user", None)
    if not usuario or not usuario.is_authenticated:
        return []
    # Uma coleção tem um campo por entrada: os mais usados saem uma vez por página (ADR 0097).
    em_uso = getattr(request, "_topicos_em_uso", None)
    if em_uso is None:
        em_uso = request._topicos_em_uso = servicos.topicos_em_uso(usuario)
    return servicos.topicos_sugeridos(usuario, getattr(registro, "id", None), em_uso)


@register.simple_tag
def avatar(usuario, classe: str = "") -> str:
    """O avatar de alguém: o bichinho escolhido ou a inicial (ADR 0070)."""
    from .. import avatares

    try:
        p = usuario.perfil
    except Exception:  # sem perfil ainda
        p = None
    nome = usuario.get_full_name() or usuario.username
    cls = f"avatar {classe}".strip()
    if p and p.avatar in avatares.BICHOS:
        return format_html('<span class="{} com-bicho">{}</span>', cls,
                           avatares.svg(p.avatar, p.cor_avatar))
    return format_html('<span class="{}" aria-hidden="true">{}</span>', cls, nome[:1].upper())


@register.simple_tag
def bicho(slug: str, cor: str = "") -> str:
    from .. import avatares

    return avatares.svg(slug, cor)


@register.filter
def editavel_por(item, usuario) -> bool:
    """O usuário pode editar os dados deste item do catálogo? (ADR 0086)"""
    from tracker.servicos import pode_editar_item

    return pode_editar_item(usuario, item)


@register.filter
def notificacao_fixa(cronometro) -> dict:
    """Conteúdo da notificação fixa do cronômetro (ADR 0094)."""
    from ..avisos import notificacao_fixa as fixa

    return fixa(cronometro)


@register.simple_tag(takes_context=True)
def marca_conta(context):
    """A marca da conta para a fila do uso sem rede (ADR 0133)."""
    from ..offline import marca_conta as marca

    return marca(context.get("user"))
