"""Sessões de estudo, cronômetro, meta semanal, ofensiva e números do dashboard.

Tudo aqui é pessoal: nenhuma função expõe sessões de um usuário a outro.

A ofensiva conta SEMANAS seguidas com a meta cumprida (segunda a domingo), e não
dias: estudo acadêmico é irregular, e uma semana de banca não deveria zerar meses
de constância. A semana corrente entra na conta assim que a meta é batida; até lá,
ela ainda não quebra a sequência.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from django.db import transaction
from django.db.models import Max, Q, Sum
from django.utils import timezone

from .models import (
    Colecao,
    Cronometro,
    Entrada,
    MetaAnual,
    MetaEstudo,
    MetaRecorte,
    Registro,
    Sessao,
    Status,
    TipoItem,
    TipoMeta,
)
from .servicos import PLURAL_TIPO, Invalido, NaoEncontrado, aplicar_datas, meu_registro

MAX_MINUTOS = 720  # 12 h: acima disso, quase certamente esqueceram o cronômetro ligado


# --- Sessões ----------------------------------------------------------------


def _avancar(r: Registro, data: date, posicao: int | None) -> None:
    """Uma sessão põe o item em andamento e, se informada, atualiza onde parei."""
    anterior = r.status
    if posicao is not None:
        if posicao < 0 or (r.total and posicao > r.total):
            raise Invalido(f"onde parei deve ficar entre 0 e {r.total}" if r.total
                           else "onde parei não pode ser negativo")
        r.posicao = posicao
    if r.status == Status.QUERO_ESTUDAR:
        r.status = Status.ESTUDANDO
    if r.iniciado_em is None or data < r.iniciado_em:
        r.iniciado_em = data
    aplicar_datas(r, anterior)
    r.save()


NOTA_MAX = 2000


@transaction.atomic
def registrar_sessao(usuario, registro_id: int, minutos: int, data: date | None = None,
                     nota: str = "", posicao: int | None = None) -> Sessao:
    r = meu_registro(usuario, registro_id)
    from .revisao import registro_da_revisao

    pratica = registro_da_revisao(usuario)
    if pratica is not None and pratica.id == r.id:
        raise Invalido("o tempo da revisão de cartões vem da tela Revisar; "
                       "para corrigir, edite a sessão do dia")
    if not 1 <= minutos <= MAX_MINUTOS:
        raise Invalido(f"a sessão deve ter entre 1 e {MAX_MINUTOS} minutos")
    hoje = timezone.localdate()
    data = data or hoje
    if data > hoje:
        raise Invalido("a sessão não pode ser no futuro")
    _avancar(r, data, posicao)
    return Sessao.objects.create(usuario=usuario, registro=r, data=data, minutos=minutos,
                                 nota=nota[:NOTA_MAX], posicao=posicao)


def editar_sessao(usuario, sessao_id: int, minutos: int, data: date, nota: str = "",
                  posicao: int | None = None) -> Sessao:
    """Corrige uma sessão já gravada (tempo, dia, anotações, onde parei)."""
    s = Sessao.objects.select_related("registro").filter(id=sessao_id, usuario=usuario).first()
    if not s:
        raise NaoEncontrado("sessão não encontrada")
    if not 1 <= minutos <= MAX_MINUTOS:
        raise Invalido(f"a sessão deve ter entre 1 e {MAX_MINUTOS} minutos")
    if data > timezone.localdate():
        raise Invalido("a sessão não pode ser no futuro")
    if posicao is not None and posicao != s.posicao:
        _avancar(s.registro, data, posicao)
    if s.inicio and data != s.data:  # mudou o dia: a hora guardada já não vale
        s.inicio = None
    s.minutos, s.data, s.nota, s.posicao = minutos, data, nota[:NOTA_MAX], posicao
    s.save()
    return s


def remover_sessao(usuario, sessao_id: int) -> None:
    if not Sessao.objects.filter(id=sessao_id, usuario=usuario).delete()[0]:
        raise NaoEncontrado("sessão não encontrada")


def sessoes_do_registro(usuario, registro_id: int, limite: int = 10):
    return Sessao.objects.filter(usuario=usuario, registro_id=registro_id)[:limite]


def minutos_por_registro(usuario) -> dict[int, int]:
    linhas = (Sessao.objects.filter(usuario=usuario).values("registro_id")
              .annotate(total=Sum("minutos")))
    return {x["registro_id"]: x["total"] for x in linhas}


@dataclass
class SemanaDoHabito:
    """Os 7 dias desta semana (seg–dom) de um item: praticado ou não, e a meta."""
    dias: list[tuple[date, bool]]
    meta: int | None
    hoje: date

    @property
    def feitos(self) -> int:
        return sum(f for _, f in self.dias)

    @property
    def cumprida(self) -> bool:
        return bool(self.meta) and self.feitos >= self.meta


def semanas(registros, hoje: date | None = None) -> dict[int, SemanaDoHabito]:
    """A semana de cada registro, numa consulta só."""
    hoje = hoje or timezone.localdate()
    segunda = hoje - timedelta(days=hoje.weekday())
    feitos: dict[int, set[date]] = {}
    for rid, dia in (Sessao.objects.filter(registro__in=[r.id for r in registros],
                                           data__gte=segunda, data__lte=hoje)
                     .values_list("registro_id", "data").distinct()):
        feitos.setdefault(rid, set()).add(dia)
    dias = [segunda + timedelta(days=i) for i in range(7)]
    return {r.id: SemanaDoHabito([(d, d in feitos.get(r.id, set())) for d in dias],
                                 r.meta_semanal, hoje)
            for r in registros}


@dataclass
class ForcaDoHabito:
    percentual: int
    semanas: int  # quantas semanas entraram na conta

    @property
    def rotulo(self) -> str:
        if self.percentual >= 70:
            return "firme"
        if self.percentual >= 40:
            return "em formação"
        return "começando"


FORCA_PESO = 0.25  # quanto cada semana pesa; a nota sobe e cai aos poucos


def forca_do_habito(registro: Registro, hoje: date | None = None,
                    max_semanas: int = 26) -> ForcaDoHabito | None:
    """Nota de 0 a 100% (média móvel exponencial do cumprimento semanal da meta), no estilo
    do Loop Habit Tracker: falhar uma semana baixa a nota, não zera. Conta desde a semana
    da primeira sessão; a semana atual só entra quando a meta já foi cumprida, para não
    punir quem ainda está no meio da semana."""
    if not registro.meta_semanal:
        return None
    hoje = hoje or timezone.localdate()
    segunda = inicio_da_semana(hoje)
    dias = set(Sessao.objects.filter(registro=registro, data__lte=hoje)
               .values_list("data", flat=True).distinct())
    if not dias:
        return ForcaDoHabito(0, 0)
    inicio = max(inicio_da_semana(min(dias)), segunda - timedelta(weeks=max_semanas))
    forca, n, semana = 0.0, 0, inicio
    while semana <= segunda:
        feitos = sum(1 for k in range(7) if semana + timedelta(days=k) in dias)
        razao = min(feitos / registro.meta_semanal, 1.0)
        if semana < segunda or razao >= 1:
            forca = forca * (1 - FORCA_PESO) + razao * FORCA_PESO
            n += 1
        semana += timedelta(weeks=1)
    return ForcaDoHabito(round(forca * 100), n)


@dataclass
class ParaContinuar:
    registro: Registro
    ultima: date | None
    minutos_semana: int
    semana: SemanaDoHabito | None = None


def para_continuar(usuario, n: int = 3, hoje: date | None = None) -> list[ParaContinuar]:
    """Os itens em andamento estudados por último (um toque para retomar). Completa com
    itens "Em andamento" ainda sem sessão. Fora: arquivados, concluídos e os hábitos com
    meta, que têm a lista própria do dia (do_dia)."""
    hoje = hoje or timezone.localdate()
    segunda = hoje - timedelta(days=hoje.weekday())
    vivos = (Registro.objects.filter(usuario=usuario, arquivado=False, meta_semanal__isnull=True)
             .exclude(status=Status.CONCLUIDO))
    # A "Revisão de cartões" sem meta não entra em Continuar: retoma-se pelo Revisar (ADR 0131).
    from .revisao import registro_da_revisao

    pratica = registro_da_revisao(usuario)
    if pratica is not None:
        vivos = vivos.exclude(id=pratica.id)
    recentes = list(
        vivos.annotate(
            ultima=Max("sessoes__data"),
            semana=Sum("sessoes__minutos", filter=Q(sessoes__data__gte=segunda)),
        ).filter(ultima__isnull=False).select_related("item").order_by("-ultima", "-id")[:n]
    )
    if len(recentes) < n:
        recentes += list(vivos.filter(status=Status.ESTUDANDO, sessoes__isnull=True)
                         .select_related("item").order_by("-atualizado_em")[:n - len(recentes)])
    return [ParaContinuar(r, getattr(r, "ultima", None), getattr(r, "semana", None) or 0, None)
            for r in recentes]


@dataclass
class DoDia:
    """Um hábito na lista de hoje: feito ou não, e como vai a semana."""
    registro: Registro
    minutos_hoje: int
    semana: SemanaDoHabito
    ultimos_minutos: int  # sugestão para "✓ feito"
    revisao: bool = False  # a "Revisão de cartões" (ADR 0131): começa pelo Revisar

    @property
    def feito(self) -> bool:
        return self.minutos_hoje > 0


def do_dia(usuario, hoje: date | None = None) -> list[DoDia]:
    """Os itens com meta do hábito: primeiro os que faltam hoje, depois os feitos."""
    hoje = hoje or timezone.localdate()
    regs = list(Registro.objects.filter(usuario=usuario, arquivado=False,
                                        meta_semanal__isnull=False)
                .exclude(status=Status.CONCLUIDO).select_related("item")
                .annotate(hoje_min=Sum("sessoes__minutos", filter=Q(sessoes__data=hoje)))
                .order_by("item__titulo"))
    if not regs:
        return []
    sem = semanas(regs, hoje)
    ultimos = {}
    for rid, m in (Sessao.objects.filter(registro__in=regs).order_by("registro_id", "-data", "-id")
                   .values_list("registro_id", "minutos")):
        ultimos.setdefault(rid, m)
    from .revisao import registro_da_revisao

    pratica = registro_da_revisao(usuario)
    itens = [DoDia(r, r.hoje_min or 0, sem[r.id], ultimos.get(r.id, 10),
                   pratica is not None and r.id == pratica.id) for r in regs]
    return sorted(itens, key=lambda d: d.feito)


# --- Cronômetro -------------------------------------------------------------


def cronometro_ativo(usuario) -> Cronometro | None:
    return Cronometro.objects.select_related("registro__item").filter(usuario=usuario).first()


@transaction.atomic
def iniciar_cronometro(usuario, registro_id: int, agora: datetime | None = None,
                       foco: bool = False) -> Cronometro:
    """Começa a contar. Se já havia outro rodando, ele é encerrado e salvo antes.
    Com foco=True, é um bloco de FOCO_MINUTOS (Pomodoro)."""
    r = meu_registro(usuario, registro_id)
    agora = agora or timezone.now()
    parar_cronometro(usuario, agora=agora)
    return Cronometro.objects.create(usuario=usuario, registro=r, inicio=agora,
                                     foco_minutos=FOCO_MINUTOS if foco else None)


FOCO_MINUTOS = 25
FOCO_PAUSA = 5


def mais_um_bloco(usuario, agora: datetime | None = None) -> Cronometro | None:
    """Depois de um bloco (e da pausa), mais FOCO_MINUTOS de foco a partir de agora."""
    c = Cronometro.objects.filter(usuario=usuario).first()
    if c and c.foco_minutos:
        if c.pausado:
            c = retomar_cronometro(usuario, agora)
        c.foco_minutos = c.segundos(agora) // 60 + FOCO_MINUTOS
        c.save(update_fields=["foco_minutos"])
    return c


@transaction.atomic
def parar_cronometro(usuario, nota: str = "", agora: datetime | None = None,
                     posicao: int | None = None, minutos: int | None = None) -> Sessao | None:
    """Encerra o cronômetro e grava a sessão. Menos de 1 minuto é descartado.
    `minutos` corrige o tempo medido (ex.: esqueceu o cronômetro ligado)."""
    c = Cronometro.objects.filter(usuario=usuario).first()
    if not c:
        return None
    agora = agora or timezone.now()
    if minutos is not None and not 0 <= minutos <= MAX_MINUTOS:
        raise Invalido(f"a sessão deve ter entre 1 e {MAX_MINUTOS} minutos")
    minutos = min(c.segundos(agora) // 60, MAX_MINUTOS) if minutos is None else minutos
    c.delete()
    if minutos < 1:
        return None
    data = timezone.localdate(c.inicio)
    _avancar(c.registro, data, posicao)
    return Sessao.objects.create(
        usuario=usuario, registro=c.registro, data=data,
        minutos=minutos, nota=(nota or c.nota)[:NOTA_MAX], posicao=posicao,
        inicio=agora - timedelta(minutes=minutos),  # fim menos o tempo contado (sem pausas)
    )


def anotar_cronometro(usuario, texto: str) -> Cronometro | None:
    """Guarda o rascunho da nota durante a sessão (sem esperar o fim)."""
    c = Cronometro.objects.filter(usuario=usuario).first()
    if c:
        c.nota = texto[:NOTA_MAX]
        c.save(update_fields=["nota"])
    return c


def descartar_cronometro(usuario) -> bool:
    """Desliga o cronômetro sem gravar nada (sessão iniciada por engano, ou interrompida)."""
    return Cronometro.objects.filter(usuario=usuario).delete()[0] > 0


def pausar_cronometro(usuario, agora: datetime | None = None) -> Cronometro | None:
    """Pausa o cronômetro: o tempo para de contar até retomar. Sem efeito se já pausado."""
    c = Cronometro.objects.filter(usuario=usuario).first()
    if c and not c.pausado:
        c.pausado_em = agora or timezone.now()
        c.save(update_fields=["pausado_em"])
    return c


def retomar_cronometro(usuario, agora: datetime | None = None) -> Cronometro | None:
    """Volta a contar depois de uma pausa, sem contar o tempo em que ficou pausado."""
    c = Cronometro.objects.filter(usuario=usuario).first()
    if c and c.pausado:
        agora = agora or timezone.now()
        c.inicio += agora - c.pausado_em
        c.pausado_em = None
        c.save(update_fields=["inicio", "pausado_em"])
    return c


# --- Meta e ofensiva --------------------------------------------------------


def meta_de(usuario) -> MetaEstudo:
    return MetaEstudo.objects.get_or_create(usuario=usuario)[0]


def definir_meta(usuario, tipo: str, valor: int) -> MetaEstudo:
    if tipo not in TipoMeta.values:
        raise Invalido("tipo de meta inválido")
    limite = 7 if tipo == TipoMeta.DIAS else 10080
    if not 1 <= valor <= limite:
        raise Invalido(f"a meta deve ficar entre 1 e {limite}")
    m = meta_de(usuario)
    m.tipo, m.valor = tipo, valor
    m.save()
    return m


def inicio_da_semana(d: date) -> date:
    return d - timedelta(days=d.weekday())


@dataclass
class Semana:
    inicio: date
    dias: int
    minutos: int
    meta: MetaEstudo
    sessoes: int = 0

    @property
    def fim(self) -> date:
        return self.inicio + timedelta(days=6)

    @property
    def feito(self) -> int:
        return self.dias if self.meta.tipo == TipoMeta.DIAS else self.minutos

    @property
    def cumprida(self) -> bool:
        return self.feito >= self.meta.valor

    @property
    def percentual(self) -> int:
        return min(100, round(100 * self.feito / self.meta.valor))


def _semanas(usuario, ate: date, quantas: int, filtro: Q | None = None,
             meta=None) -> list[Semana]:
    """As `quantas` semanas que terminam na semana de `ate`, da mais antiga à atual.

    `filtro` restringe as sessões (um tipo, uma coleção, um item; ADR 0046) e `meta`
    troca a meta "Geral" pela de um recorte (ADR 0047)."""
    meta = meta or meta_de(usuario)
    atual = inicio_da_semana(ate)
    primeira = atual - timedelta(weeks=quantas - 1)
    dias, minutos, sessoes = defaultdict(set), defaultdict(int), defaultdict(int)
    qs = Sessao.objects.filter(usuario=usuario, data__gte=primeira,
                               data__lte=atual + timedelta(days=6))
    if filtro is not None:
        qs = qs.filter(filtro)
    for d, m in qs.values_list("data", "minutos"):
        s = inicio_da_semana(d)
        dias[s].add(d)
        minutos[s] += m
        sessoes[s] += 1
    return [
        Semana(s, len(dias[s]), minutos[s], meta, sessoes[s])
        for s in (primeira + timedelta(weeks=k) for k in range(quantas))
    ]


@dataclass
class Ofensiva:
    semanas: int
    semana_atual: Semana


def ofensiva(usuario, hoje: date | None = None, horizonte: int = 104) -> Ofensiva:
    hoje = hoje or timezone.localdate()
    semanas = _semanas(usuario, hoje, horizonte)
    atual = semanas[-1]
    anteriores = semanas[:-1]
    n = 1 if atual.cumprida else 0
    for s in reversed(anteriores):
        if not s.cumprida:
            break
        n += 1
    return Ofensiva(n, atual)


def maior_ofensiva(usuario, hoje: date | None = None, horizonte: int = 104) -> int:
    """A maior sequência de semanas cumpridas nos últimos `horizonte` (perfil, ADR 0070)."""
    maior = atual = 0
    for s in _semanas(usuario, hoje or timezone.localdate(), horizonte):
        atual = atual + 1 if s.cumprida else 0
        maior = max(maior, atual)
    return maior


@dataclass
class Constancia:
    """O que o perfil mostra para motivar: só números, nada do conteúdo (ADR 0070)."""
    ofensiva: int
    maior_ofensiva: int
    minutos_no_ano: int
    dias_no_ano: int
    ano: int
    calendario: "Calendario"
    # Números de itens (análise de 06/12): contam também os privados, mas só como número.
    em_andamento: int = 0
    por_tipo: list[tuple[int, str]] = None  # (quantos, "livros") em andamento
    concluidos_no_ano: int = 0

    @property
    def sem_estudo(self) -> bool:
        """Nenhum estudo nos últimos 12 meses: o perfil mostra uma frase no lugar do painel
        zerado e do calendário vazio (ADR 0113)."""
        return not self.calendario.dias_com_estudo and not self.maior_ofensiva


def constancia(usuario, hoje: date | None = None) -> Constancia:
    hoje = hoje or timezone.localdate()
    sessoes = Sessao.objects.filter(usuario=usuario, data__year=hoje.year)
    return Constancia(
        ofensiva=ofensiva(usuario, hoje).semanas,
        maior_ofensiva=maior_ofensiva(usuario, hoje),
        minutos_no_ano=sessoes.aggregate(t=Sum("minutos"))["t"] or 0,
        dias_no_ano=sessoes.values("data").distinct().count(),
        ano=hoje.year,
        calendario=calendario(usuario, hoje),
        **_numeros_de_itens(usuario, hoje),
    )


def _numeros_de_itens(usuario, hoje: date) -> dict:
    """Em andamento (por tipo) e concluídos no ano. "Quero fazer" e "Em espera" ficam de
    fora: no perfil, parecem lista de pendências, não motivação."""
    from django.db.models import Count

    from .servicos import PLURAL_TIPO

    andamento = (Registro.objects.filter(usuario=usuario, status=Status.ESTUDANDO,
                                         arquivado=False)
                 .values_list("item__tipo").annotate(n=Count("id")).order_by("-n"))
    nomes = dict(TipoItem.choices)
    por_tipo = [(n, (PLURAL_TIPO.get(t, nomes.get(t, t)) if n > 1 else nomes.get(t, t)).lower())
                for t, n in andamento]
    return {
        "em_andamento": sum(n for n, _ in por_tipo),
        "por_tipo": por_tipo,
        "concluidos_no_ano": Registro.objects.filter(
            usuario=usuario, status=Status.CONCLUIDO, concluido_em__year=hoje.year).count(),
    }


@dataclass
class Amigo:
    """Uma linha da aba Amigos (ADR 0071): a semana de quem você segue, sem conteúdo."""
    usuario: object
    eu: bool
    oculto: bool  # a pessoa escondeu a constância
    semana: list[bool]  # seg..dom, estudou ou não
    ofensiva: int
    ultimo: date | None
    hoje: date
    # Minutos de hoje, só para você e para amigos mútuos que compartilham (ADR 0077).
    minutos_hoje: int | None = None
    # A meta geral da semana já cumprida: os quadrados ficam verdes, como no Início (rodada 43).
    cumprida: bool = False

    @property
    def dias(self) -> list[tuple[str, bool, str]]:
        """(letra, estudou, "hoje"/"futuro"/"") de seg a dom, para as bolinhas."""
        hoje = self.hoje.weekday()
        return [(letra, feito, "hoje" if i == hoje else "futuro" if i > hoje else "")
                for i, (letra, feito) in enumerate(zip("STQQSSD", self.semana, strict=True))]

    @property
    def estudou_hoje(self) -> bool:
        return self.ultimo == self.hoje

    @property
    def quando(self) -> str:
        if not self.ultimo:
            return "ainda sem estudo"
        dias = (self.hoje - self.ultimo).days
        return {0: "estudou hoje", 1: "estudou ontem"}.get(dias, f"há {dias} dias")


def amigos(usuario, hoje: date | None = None) -> list[Amigo]:
    """Você e quem você segue, com a semana de cada um: quem estudou hoje vem antes."""
    from django.contrib.auth import get_user_model

    from .models import Perfil, Seguir

    hoje = hoje or timezone.localdate()
    seg = inicio_da_semana(hoje)
    seguidos = Seguir.objects.filter(seguidor=usuario).values_list("seguido_id", flat=True)
    ids = [usuario.id, *seguidos]
    pessoas = {u.id: u for u in get_user_model().objects.filter(id__in=ids)
               .select_related("perfil")}
    # Quem esconde de você (ADR 0117): "só eu", ou "amigos" sem te seguir de volta.
    me_seguem = set(Seguir.objects.filter(seguido=usuario, seguidor_id__in=ids)
                    .values_list("seguidor_id", flat=True))
    para = dict(Perfil.objects.filter(usuario_id__in=ids)
                .values_list("usuario_id", "constancia_para"))
    ocultos = {uid for uid in ids if uid != usuario.id and (
        para.get(uid, Perfil.ConstanciaPara.AMIGOS) == Perfil.ConstanciaPara.NINGUEM
        or para.get(uid, Perfil.ConstanciaPara.AMIGOS) == Perfil.ConstanciaPara.AMIGOS
        and uid not in me_seguem)}
    dias = defaultdict(set)
    for uid, d in (Sessao.objects.filter(usuario_id__in=ids, data__gte=seg, data__lte=hoje)
                   .values_list("usuario_id", "data").distinct()):
        dias[uid].add(d)
    ultimos = dict(Sessao.objects.filter(usuario_id__in=ids).values("usuario_id")
                   .annotate(u=Max("data")).values_list("usuario_id", "u"))
    veem_minutos = {usuario.id} | _minutos_visiveis_para(usuario, set(seguidos))
    min_hoje = dict(Sessao.objects.filter(usuario_id__in=veem_minutos, data=hoje)
                    .values("usuario_id").annotate(m=Sum("minutos"))
                    .values_list("usuario_id", "m"))
    linhas = []
    for uid in ids:
        u = pessoas.get(uid)
        if u is None:
            continue
        oculto = uid in ocultos
        of = None if oculto else ofensiva(u, hoje)
        linhas.append(Amigo(
            usuario=u, eu=uid == usuario.id, oculto=oculto,
            semana=[] if oculto else [seg + timedelta(days=i) in dias[uid] for i in range(7)],
            ofensiva=0 if oculto else of.semanas,
            cumprida=bool(of and of.semana_atual and of.semana_atual.cumprida),
            ultimo=None if oculto else ultimos.get(uid), hoje=hoje,
            minutos_hoje=min_hoje.get(uid, 0) if uid in veem_minutos and not oculto else None))
    eu, outros = linhas[0], linhas[1:]
    outros.sort(key=lambda a: (a.oculto, -(a.ultimo or date.min).toordinal(),
                               (a.usuario.get_full_name() or a.usuario.username).lower()))
    return [eu, *outros]


def _minutos_visiveis_para(visitante, candidatos: set[int]) -> set[int]:
    """Quem, entre os candidatos, mostra os minutos ao visitante (ADR 0077): os dois ligaram
    "Comparar minutos com amigos" e um segue o outro nos dois sentidos."""
    from .models import Perfil, Seguir

    if not candidatos or not Perfil.objects.filter(
            usuario=visitante, compartilhar_minutos=True).exists():
        return set()
    sigo = set(Seguir.objects.filter(seguidor=visitante, seguido_id__in=candidatos)
               .values_list("seguido_id", flat=True))
    me_seguem = set(Seguir.objects.filter(seguido=visitante, seguidor_id__in=sigo)
                    .values_list("seguidor_id", flat=True))
    # Amigos mútuos que também mostram a constância a amigos (ADR 0117).
    return set(Perfil.objects.filter(usuario_id__in=me_seguem, compartilhar_minutos=True)
               .exclude(constancia_para=Perfil.ConstanciaPara.NINGUEM)
               .values_list("usuario_id", flat=True))


@dataclass
class Comparacao:
    """Você × amigo nesta semana, em minutos por dia (ADR 0077)."""

    letras: str
    dele: list[int]
    meus: list[int]
    hoje: int  # índice do dia de hoje (0 = segunda)

    @property
    def total_dele(self) -> int:
        return sum(self.dele)

    @property
    def total_meu(self) -> int:
        return sum(self.meus)

    @property
    def dias(self) -> list[tuple[str, int, int, bool]]:
        """(letra, minutos dele, meus minutos, futuro) de seg a dom."""
        return [(letra, d, m, i > self.hoje)
                for i, (letra, d, m) in enumerate(zip(self.letras, self.dele, self.meus,
                                                      strict=True))]

    @property
    def escala(self) -> int:
        """Minutos que valem a altura toda (ADR 0092). Se o maior dia passa de 3× o segundo
        maior, a escala segue o segundo (× 1,5) e a barra maior é cortada no topo."""
        valores = sorted([*self.dele, *self.meus], reverse=True)
        maior, segundo = valores[0], valores[1]
        if segundo and maior > 3 * segundo:
            return segundo * 3 // 2
        return max(maior, 1)

    @property
    def barras(self) -> list[tuple[str, "Barra", "Barra", bool]]:
        """(letra, barra minha, barra dele, futuro) de seg a dom, com a altura já em %."""
        escala = self.escala
        return [(letra, Barra.de(m, escala), Barra.de(d, escala), futuro)
                for letra, d, m, futuro in self.dias]


@dataclass(frozen=True)
class Barra:
    """Uma barra da comparação: altura em %, cortada se passa da escala (ADR 0092)."""

    minutos: int
    altura: int
    cortada: bool

    @classmethod
    def de(cls, minutos: int, escala: int) -> "Barra":
        if minutos > escala:
            return cls(minutos, 100, True)
        return cls(minutos, round(100 * minutos / escala), False)


def comparacao(visitante, dono, hoje: date | None = None) -> Comparacao | None:
    """Minutos por dia desta semana, dele e meus, se os dois compartilham e se seguem."""
    if visitante.id == dono.id or dono.id not in _minutos_visiveis_para(visitante, {dono.id}):
        return None
    hoje = hoje or timezone.localdate()
    seg = inicio_da_semana(hoje)
    por_dia = defaultdict(int)
    for uid, d, m in (Sessao.objects.filter(usuario_id__in=[visitante.id, dono.id],
                                            data__gte=seg, data__lte=hoje)
                      .values("usuario_id", "data").annotate(m=Sum("minutos"))
                      .values_list("usuario_id", "data", "m")):
        por_dia[(uid, d)] = m
    dias = [seg + timedelta(days=i) for i in range(7)]
    return Comparacao(letras="STQQSSD", dele=[por_dia[(dono.id, d)] for d in dias],
                      meus=[por_dia[(visitante.id, d)] for d in dias], hoje=hoje.weekday())


def semana_de(usuario, hoje: date | None = None) -> tuple[Amigo, Semana]:
    """A semana de uma pessoa para o perfil (ADR 0076): as bolinhas e a meta da semana."""
    hoje = hoje or timezone.localdate()
    seg = inicio_da_semana(hoje)
    dias = set(Sessao.objects.filter(usuario=usuario, data__gte=seg, data__lte=hoje)
               .values_list("data", flat=True))
    ultimo = Sessao.objects.filter(usuario=usuario).aggregate(u=Max("data"))["u"]
    of = ofensiva(usuario, hoje)
    amigo = Amigo(usuario=usuario, eu=False, oculto=False,
                  semana=[seg + timedelta(days=i) in dias for i in range(7)],
                  ofensiva=of.semanas, ultimo=ultimo, hoje=hoje)
    return amigo, of.semana_atual


# --- Dashboard --------------------------------------------------------------


@dataclass
class Painel:
    ofensiva: Ofensiva
    semanas: list[Semana]
    total_minutos: int
    por_item: list[tuple[str, int, int]]  # (título, registro_id, minutos)
    por_topico: list[tuple[str, int]]
    por_colecao: list[tuple[str, int, int]]  # (nome, colecao_id, minutos)


def painel(usuario, hoje: date | None = None, semanas: int = 12) -> Painel:
    hoje = hoje or timezone.localdate()
    qs = Sessao.objects.filter(usuario=usuario)
    por_item = (qs.values("registro_id", "registro__item__titulo")
                .annotate(t=Sum("minutos")).order_by("-t")[:10])
    por_topico = (qs.filter(registro__topicos__isnull=False)
                  .values("registro__topicos__nome").annotate(t=Sum("minutos")).order_by("-t"))
    por_colecao = (qs.filter(registro__entradas__colecao__usuario=usuario)
                   .values("registro__entradas__colecao_id", "registro__entradas__colecao__nome")
                   .annotate(t=Sum("minutos")).order_by("-t"))
    return Painel(
        ofensiva=ofensiva(usuario, hoje),
        semanas=_semanas(usuario, hoje, semanas),
        total_minutos=qs.aggregate(t=Sum("minutos"))["t"] or 0,
        por_item=[(x["registro__item__titulo"], x["registro_id"], x["t"]) for x in por_item],
        por_topico=[(x["registro__topicos__nome"], x["t"]) for x in por_topico],
        por_colecao=[(x["registro__entradas__colecao__nome"],
                      x["registro__entradas__colecao_id"], x["t"]) for x in por_colecao],
    )


# --- Gráfico das semanas com filtro (ADR 0046) ---------------------------------


@dataclass
class Opcao:
    valor: str  # "t:livro", "c:3", "i:12"
    rotulo: str
    grupo: str  # "Tipo", "Coleção", "Item"


def opcoes_do_grafico(usuario, hoje: date | None = None) -> list[Opcao]:
    """O que dá para filtrar: tipos e coleções com sessões, e os itens mais estudados
    nas últimas 12 semanas."""
    hoje = hoje or timezone.localdate()
    qs = Sessao.objects.filter(usuario=usuario)
    rotulos = dict(TipoItem.choices)
    tipos = sorted({t for t in qs.values_list("registro__item__tipo", flat=True)},
                   key=lambda t: rotulos.get(t, t))
    opcoes = [Opcao(f"t:{t}", PLURAL_TIPO.get(t, rotulos.get(t, t)), "Tipo") for t in tipos]
    cols = (Colecao.objects.filter(usuario=usuario, entradas__registro__sessoes__isnull=False)
            .distinct().order_by("nome").values_list("id", "nome"))
    opcoes += [Opcao(f"c:{cid}", nome, "Coleção") for cid, nome in cols]
    desde = inicio_da_semana(hoje) - timedelta(weeks=11)
    itens = (qs.filter(data__gte=desde).values("registro_id", "registro__item__titulo")
             .annotate(t=Sum("minutos")).order_by("-t")[:12])
    opcoes += [Opcao(f"i:{x['registro_id']}", x["registro__item__titulo"], "Item")
               for x in sorted(itens, key=lambda x: x["registro__item__titulo"].lower())]
    return opcoes


def filtro_do_grafico(usuario, valor: str) -> tuple[Q | None, str]:
    """Traduz o valor escolhido num filtro de sessões e no rótulo; valor estranho = tudo."""
    tipo, _, chave = (valor or "").partition(":")
    if tipo == "t" and chave in TipoItem.values:
        return Q(registro__item__tipo=chave), PLURAL_TIPO.get(chave, chave)
    if tipo in ("c", "i") and chave.isdigit():
        if tipo == "c":
            col = Colecao.objects.filter(usuario=usuario, id=int(chave)).first()
            if col:
                ids = Entrada.objects.filter(colecao=col).values("registro_id")
                return Q(registro_id__in=ids), col.nome
        else:
            r = (Registro.objects.filter(usuario=usuario, id=int(chave))
                 .select_related("item").first())
            if r:
                return Q(registro_id=r.id), r.item.titulo
    return None, ""


def semanas_do_grafico(usuario, valor: str = "", hoje: date | None = None, quantas: int = 12):
    """(semanas, rótulo do filtro, filtrado?, tem meta?). Com filtro, o ✓ só aparece se o
    recorte tiver meta própria (ADR 0047)."""
    filtro, rotulo = filtro_do_grafico(usuario, valor)
    meta = None
    if filtro is not None:
        meta = MetaRecorte.objects.filter(usuario=usuario, recorte=valor).first()
        if meta is None and valor.startswith("i:"):
            r = Registro.objects.filter(usuario=usuario, id=int(valor[2:])).first()
            if r and r.meta_semanal:
                meta = MetaEstudo(tipo=TipoMeta.DIAS, valor=r.meta_semanal)
    semanas = _semanas(usuario, hoje or timezone.localdate(), quantas, filtro, meta)
    return semanas, rotulo, filtro is not None, filtro is None or meta is not None


@dataclass
class ResumoHabitos:
    total: int
    no_ritmo: int  # cumpridos ou que ainda dá para cumprir até domingo
    cumpridos: int

    @property
    def ainda_da(self) -> int:
        """Ainda não cumpridos, mas dá tempo até domingo."""
        return self.no_ritmo - self.cumpridos

    @property
    def nao_da_mais(self) -> int:
        return self.total - self.no_ritmo


def resumo_dos_habitos(usuario, hoje: date | None = None) -> ResumoHabitos:
    """Itens com meta semanal (hábitos), em uma linha para o Progresso (ADR 0047)."""
    hoje = hoje or timezone.localdate()
    registros = list(Registro.objects.filter(usuario=usuario, meta_semanal__gt=0,
                                             arquivado=False))
    no_ritmo = cumpridos = 0
    for sem in semanas(registros, hoje).values():
        possivel = sem.feitos + sum(1 for d, f in sem.dias if d >= hoje and not f)
        cumpridos += sem.cumprida
        no_ritmo += possivel >= (sem.meta or 0)
    return ResumoHabitos(len(registros), no_ritmo, cumpridos)


# --- Metas da semana por recorte (ADR 0047) ------------------------------------

MAX_METAS_RECORTE = 5


def recortes_para_meta(usuario) -> list[Opcao]:
    """Tipos e coleções que podem ter meta (todos, não só os já estudados)."""
    rotulos = dict(TipoItem.choices)
    opcoes = [Opcao(f"t:{t}", PLURAL_TIPO.get(t, rotulos[t]), "Tipo")
              for t in sorted(TipoItem.values, key=lambda t: PLURAL_TIPO.get(t, t))]
    opcoes += [Opcao(f"c:{cid}", nome, "Coleção") for cid, nome in
               Colecao.objects.filter(usuario=usuario).order_by("nome").values_list("id", "nome")]
    return opcoes


def definir_meta_recorte(usuario, recorte: str, tipo: str, valor: int) -> MetaRecorte | MetaEstudo:
    """Cria ou troca a meta de um recorte; recorte vazio = a meta "Geral"."""
    if not recorte:
        return definir_meta(usuario, tipo, valor)
    if not recorte.startswith(("t:", "c:")) or filtro_do_grafico(usuario, recorte)[0] is None:
        raise Invalido("escolha um tipo ou uma coleção")
    if tipo not in TipoMeta.values:
        raise Invalido("tipo de meta inválido")
    limite = 7 if tipo == TipoMeta.DIAS else 10080
    if not 1 <= valor <= limite:
        raise Invalido(f"a meta deve ficar entre 1 e {limite}")
    existe = MetaRecorte.objects.filter(usuario=usuario, recorte=recorte).first()
    if existe is None and MetaRecorte.objects.filter(usuario=usuario).count() >= MAX_METAS_RECORTE:
        raise Invalido(f"no máximo {MAX_METAS_RECORTE} metas além da principal")
    m, _ = MetaRecorte.objects.update_or_create(usuario=usuario, recorte=recorte,
                                                defaults={"tipo": tipo, "valor": valor})
    return m


def remover_meta_recorte(usuario, meta_id: int) -> None:
    if not MetaRecorte.objects.filter(usuario=usuario, id=meta_id).delete()[0]:
        raise NaoEncontrado("meta não encontrada")


@dataclass
class LinhaDeMeta:
    rotulo: str
    semana: Semana
    ver: str  # valor do filtro do gráfico ("" = tudo)
    meta_id: int | None = None  # MetaRecorte (pode remover aqui)


def metas_da_semana(usuario, hoje: date | None = None) -> list[LinhaDeMeta]:
    """A principal e as dos recortes, com o andamento desta semana. As metas de item
    ficam no Início; aqui viram uma linha só (`resumo_dos_habitos`)."""
    hoje = hoje or timezone.localdate()
    linhas = [LinhaDeMeta("Geral", _semanas(usuario, hoje, 1)[0], "")]  # ADR 0064
    for m in MetaRecorte.objects.filter(usuario=usuario):
        filtro, rotulo = filtro_do_grafico(usuario, m.recorte)
        if filtro is None:  # a coleção foi apagada
            m.delete()
            continue
        linhas.append(LinhaDeMeta(rotulo, _semanas(usuario, hoje, 1, filtro, m)[0],
                                  m.recorte, meta_id=m.id))
    return linhas


def horas(minutos: int) -> str:
    """125 -> '2h05'; 180 -> '3h'; 40 -> '40 min'."""
    if minutos < 60:
        return f"{minutos} min"
    if minutos % 60 == 0:
        return f"{minutos // 60}h"
    return f"{minutos // 60}h{minutos % 60:02d}"


# --- Progresso dentro do item (ADR 0024) --------------------------------------


@dataclass
class Previsao:
    restante: int
    minutos: int | None  # tempo de estudo que falta, no ritmo de minutos por unidade
    dias: int | None  # dias de calendário, no ritmo desde o início

    @property
    def termino(self) -> date | None:
        return timezone.localdate() + timedelta(days=self.dias) if self.dias else None


MIN_SESSOES_RITMO = 3  # sessões com "parei em" (a 1ª é o ponto de partida)
MIN_DIAS_RITMO = 7


def previsao(r: Registro, hoje: date | None = None) -> Previsao | None:
    """Quanto falta e, quando há dados para isso, uma estimativa de tempo (ADR 0053).

    O ritmo vem só do avanço medido entre sessões que registraram "parei em": da primeira
    delas (ponto de partida) até agora. Progresso digitado de uma vez (ex.: "estou na
    seção 159") não vira ritmo. Precisa de 3 sessões assim, espalhadas por uma semana ou
    mais. Prática (Duolingo, Busuu) não ganha estimativa: o ritmo varia demais."""
    if not r.total or r.posicao is None or r.posicao >= r.total or \
            r.status == Status.CONCLUIDO:
        return None
    hoje = hoje or timezone.localdate()
    restante = r.total - r.posicao
    if r.eh_pratica:
        return Previsao(restante, None, None)
    sessoes = list(Sessao.objects.filter(registro=r).order_by("data", "id")
                   .values_list("id", "data", "minutos", "posicao"))
    marcadas = [s for s in sessoes if s[3] is not None]
    if len(marcadas) < MIN_SESSOES_RITMO:
        return Previsao(restante, None, None)
    inicio = marcadas[0]
    avanco = r.posicao - inicio[3]
    dias_corridos = (hoje - inicio[1]).days
    if avanco <= 0 or dias_corridos < MIN_DIAS_RITMO:
        return Previsao(restante, None, None)
    depois = [m for (sid, d, m, _) in sessoes if (d, sid) > (inicio[1], inicio[0])]
    minutos = round(sum(depois) / avanco * restante) if sum(depois) else None
    dias = int(-(-restante // (avanco / dias_corridos)))  # teto
    return Previsao(restante, minutos, dias)


@dataclass
class Prazo:
    """Meta "terminar até" (ADR 0107): quanto é preciso avançar para chegar no prazo."""

    data: date
    dias: int  # dias até o prazo; 0 é hoje, negativo já passou
    restante: int | None  # o que falta, na unidade do item; None sem progresso medido
    por_semana: int | None  # ritmo necessário, arredondado para cima
    por_dia: int | None  # só quando faltam menos de duas semanas
    folga: int | None  # no ritmo atual: dias antes do prazo (+) ou depois (-)

    @property
    def vencido(self) -> bool:
        return self.dias < 0

    @property
    def atrasado(self) -> bool:
        return self.folga is not None and self.folga < 0


def prazo(r: Registro, prev: Previsao | None = None,
          hoje: date | None = None) -> Prazo | None:
    """Ritmo necessário para terminar até r.terminar_ate. Usa a previsão (ritmo medido),
    quando há, para dizer se a pessoa está no ritmo."""
    if not r.terminar_ate or r.status == Status.CONCLUIDO:
        return None
    hoje = hoje or timezone.localdate()
    dias = (r.terminar_ate - hoje).days
    restante = prev.restante if prev else None
    por_semana = por_dia = folga = None
    if restante and dias > 0:
        por_semana = -(-restante * 7 // dias) if dias >= 7 else None
        por_dia = -(-restante // dias) if dias < 14 else None
    if prev and prev.dias:
        folga = (r.terminar_ate - (hoje + timedelta(days=prev.dias))).days
    return Prazo(r.terminar_ate, dias, restante, por_semana, por_dia, folga)


# --- Calendário de constância ----------------------------------------------------


@dataclass
class Dia:
    data: date
    minutos: int

    @property
    def nivel(self) -> int:
        """0 sem estudo; 1 até 30 min; 2 até 1 h; 3 até 2 h; 4 mais."""
        for nivel, limite in ((0, 0), (1, 30), (2, 60), (3, 120)):
            if self.minutos <= limite:
                return nivel
        return 4


@dataclass
class Calendario:
    semanas: list[list[Dia | None]]  # colunas de segunda a domingo; None fora do período
    meses: list[tuple[int, str]]  # (índice da coluna, rótulo do mês)
    dias_com_estudo: int
    total_minutos: int

    # Geometria do SVG: quadrados de 11 px a cada 14 px, rótulos à esquerda e em cima.
    PASSO, ESQ, TOPO = 14, 30, 16

    @property
    def celulas(self):
        for c, coluna in enumerate(self.semanas):
            for r, dia in enumerate(coluna):
                if dia:
                    yield self.ESQ + c * self.PASSO, self.TOPO + r * self.PASSO, dia

    @property
    def rotulos_meses(self):
        return [(self.ESQ + c * self.PASSO, nome) for c, nome in self.meses]

    @property
    def largura(self) -> int:
        return self.ESQ + len(self.semanas) * self.PASSO

    @property
    def altura(self) -> int:
        return self.TOPO + 7 * self.PASSO


_MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def calendario(usuario, hoje: date | None = None, dias: int = 365,
               registro_id: int | None = None) -> Calendario:
    """Mapa de calor das sessões; com registro_id, só as de um item."""
    hoje = hoje or timezone.localdate()
    inicio = hoje - timedelta(days=dias - 1)
    por_dia = defaultdict(int)
    sessoes = Sessao.objects.filter(usuario=usuario, data__gte=inicio, data__lte=hoje)
    if registro_id:
        sessoes = sessoes.filter(registro_id=registro_id)
    for d, m in sessoes.values_list("data", "minutos"):
        por_dia[d] += m
    semanas, meses = [], []
    cursor = inicio_da_semana(inicio)
    while cursor <= hoje:
        coluna = []
        for k in range(7):
            d = cursor + timedelta(days=k)
            coluna.append(Dia(d, por_dia[d]) if inicio <= d <= hoje else None)
        primeiro = next((x for x in coluna if x and x.data.day <= 7), None)
        if primeiro and (not meses or meses[-1][1] != _MESES[primeiro.data.month - 1]):
            meses.append((len(semanas), _MESES[primeiro.data.month - 1]))
        semanas.append(coluna)
        cursor += timedelta(weeks=1)
    return Calendario(semanas, meses, sum(1 for m in por_dia.values() if m),
                      sum(por_dia.values()))


# --- Meta anual e ano em números --------------------------------------------------


@dataclass
class ProgressoMetaAnual:
    meta: MetaAnual
    feitos: int

    @property
    def percentual(self) -> int:
        return min(100, round(100 * self.feitos / self.meta.quantidade))

    @property
    def rotulo(self) -> str:
        if not self.meta.tipo:
            return "itens"
        return dict(TipoItem.choices)[self.meta.tipo].split(" (")[0].lower() + "s"


def concluidos_no_ano(usuario, ano: int):
    return (Registro.objects.filter(usuario=usuario, status=Status.CONCLUIDO,
                                    concluido_em__year=ano)
            .select_related("item").order_by("concluido_em"))


def metas_do_ano(usuario, ano: int) -> list[ProgressoMetaAnual]:
    concluidos = list(concluidos_no_ano(usuario, ano).values_list("item__tipo", flat=True))
    return [ProgressoMetaAnual(m, sum(1 for t in concluidos if not m.tipo or t == m.tipo))
            for m in MetaAnual.objects.filter(usuario=usuario, ano=ano)]


def definir_meta_anual(usuario, ano: int, quantidade: int, tipo: str = "") -> MetaAnual:
    if tipo and tipo not in TipoItem.values:
        raise Invalido("tipo inválido")
    if not 2000 <= ano <= 2100 or not 1 <= quantidade <= 1000:
        raise Invalido("informe um ano válido e uma quantidade entre 1 e 1000")
    m, _ = MetaAnual.objects.update_or_create(usuario=usuario, ano=ano, tipo=tipo,
                                              defaults={"quantidade": quantidade})
    return m


def remover_meta_anual(usuario, meta_id: int) -> None:
    if not MetaAnual.objects.filter(id=meta_id, usuario=usuario).delete()[0]:
        raise NaoEncontrado("meta não encontrada")


@dataclass
class AnoEmNumeros:
    ano: int
    minutos: int
    dias_com_estudo: int
    maior_sequencia: int  # dias seguidos com estudo
    concluidos: list  # registros
    por_tipo: list[tuple[str, int]]
    topicos: list[tuple[str, int]]  # (nome, minutos)
    anos: list[int]  # anos com dados, para escolher


def ano_em_numeros(usuario, ano: int) -> AnoEmNumeros:
    sessoes = Sessao.objects.filter(usuario=usuario, data__year=ano)
    datas = sorted(set(sessoes.values_list("data", flat=True)))
    maior = atual = 0
    anterior = None
    for d in datas:
        atual = atual + 1 if anterior and (d - anterior).days == 1 else 1
        maior, anterior = max(maior, atual), d
    concluidos = list(concluidos_no_ano(usuario, ano))
    nomes = dict(TipoItem.choices)
    contagem = defaultdict(int)
    for r in concluidos:
        contagem[nomes[r.item.tipo]] += 1
    topicos = (sessoes.filter(registro__topicos__isnull=False)
               .values("registro__topicos__nome").annotate(t=Sum("minutos")).order_by("-t")[:5])
    anos = {d.year for d in Sessao.objects.filter(usuario=usuario).dates("data", "year")}
    anos |= {d.year for d in Registro.objects.filter(usuario=usuario, concluido_em__isnull=False)
             .dates("concluido_em", "year")}
    anos.add(ano)
    return AnoEmNumeros(
        ano=ano,
        minutos=sessoes.aggregate(t=Sum("minutos"))["t"] or 0,
        dias_com_estudo=len(datas),
        maior_sequencia=maior,
        concluidos=concluidos,
        por_tipo=sorted(contagem.items(), key=lambda x: -x[1]),
        topicos=[(x["registro__topicos__nome"], x["t"]) for x in topicos],
        anos=sorted(anos, reverse=True),
    )
