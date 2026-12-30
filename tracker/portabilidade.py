"""Exportação e importação em JSON versionado (ADR 0018).

A importação só acrescenta: o que a pessoa já tem fica como está. O arquivo é tratado
como não confiável — tudo é validado e nada dele é executado."""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from . import anotacoes, catalogo, crossref, producoes
from .isbn import normalizar_isbn
from .models import (
    Anotacao,
    Cartao,
    CategoriaVeiculo,
    Colecao,
    Consulta,
    Entrada,
    EtapaProducao,
    Item,
    Medida,
    MetaAnual,
    MetaEstudo,
    MetaRecorte,
    Registro,
    Secao,
    Seguir,
    Sessao,
    Status,
    TipoItem,
    TipoMeta,
    Visibilidade,
)
from .servicos import ErroDominio, definir_topicos, perfil_de

FORMATO = "academic-tracker"  # identificador do formato; fica assim por compatibilidade (ADR 0042)
VERSAO = 1
TAMANHO_MAXIMO = 5 * 1024 * 1024  # 5 MB
LIMITE_ITENS = 20_000


class ArquivoInvalido(ErroDominio):
    pass


# --- Exportação -------------------------------------------------------------


# Situação de recurso em projeto, que existia antes da ADR 0059 ("avaliando" era o padrão).
SITUACOES_ANTIGAS = {"em_uso": "Em uso", "descartada": "Descartados"}


def _veiculo(v):
    return {"nome": v.nome, "categoria": v.categoria} if v else None


def _iso(valor):
    return valor.isoformat() if valor else None


def exportar(usuario, colecao_ids: list[int] | None = None, *, mapa=None) -> dict:
    """Tudo o que é da pessoa; nada de senha nem dados de outras pessoas.
    Com `colecao_ids`, só essas coleções e os itens (com notas e sessões) que estão nelas;
    perfil, meta e quem a pessoa segue ficam de fora."""
    minhas = Colecao.objects.filter(usuario=usuario)
    if colecao_ids is not None:
        minhas = minhas.filter(id__in=colecao_ids)
    filtro = Registro.objects.filter(usuario=usuario)
    if colecao_ids is not None:
        filtro = filtro.filter(entradas__colecao__in=minhas).distinct()
    registros = list(
        filtro
        .select_related("item", "item__onde", "item__editora")
        .prefetch_related("topicos", "item__autorias__autor")
        .order_by("criado_em", "id")
    )
    ref = {r.item_id: f"i{n}" for n, r in enumerate(registros, 1)}
    if mapa is not None:
        mapa.update({ref[r.item_id]: r for r in registros})
    itens = []
    for r in registros:
        i = r.item
        itens.append({
            "ref": ref[i.id], "tipo": i.tipo, "titulo": i.titulo, "ano": i.ano,
            "doi": i.doi, "isbn": i.isbn, "paginas_total": i.paginas_total, "url": i.url,
            "autores": [{"nome": a.nome, "sobrenome": a.sobrenome, "orcid": a.orcid}
                        for a in i.lista_autores],
            "onde": _veiculo(i.onde), "editora": _veiculo(i.editora),
            "titulo_obra": i.titulo_obra, "volume": i.volume, "numero": i.numero,
            "paginas": i.paginas, "edicao": i.edicao, "grau": i.grau,
        })
    perfil = perfil_de(usuario)
    meta = MetaEstudo.objects.filter(usuario=usuario).first()
    colecoes = []
    for c in minhas.order_by("criado_em", "id"):
        entradas = c.entradas.select_related("secao", "registro").order_by("ordem", "id")
        colecoes.append({
            "nome": c.nome, "descricao": c.descricao,
            "visibilidade": c.visibilidade,
            "secoes": [{"nome": s.nome, "ordem": s.ordem, "ate": _iso(s.ate)}
                       for s in c.secoes.order_by("ordem")],
            "entradas": [{"item": ref[e.registro.item_id],
                          "secao": e.secao.nome if e.secao else None, "ordem": e.ordem,
                          "nota": e.nota}
                         for e in entradas if e.registro.item_id in ref],
        })
    completo = colecao_ids is None
    ids_colecoes = set(minhas.values_list("id", flat=True))
    ids_registros = {r.id for r in registros}
    notas = Anotacao.objects.filter(usuario=usuario).select_related(
        "registro", "colecao").prefetch_related("topicos").order_by("criado_em", "id")
    if not completo:
        notas = notas.filter(Q(registro_id__in=ids_registros) | Q(colecao_id__in=ids_colecoes))
    notas_exportadas = [{
        "_id_local": str(n.id_portatil), "titulo": n.titulo, "texto": n.texto,
        "item": ref.get(n.registro.item_id) if n.registro_id in ids_registros else None,
        "colecao": n.colecao.nome if n.colecao_id in ids_colecoes else None,
        "topicos": sorted(t.nome for t in n.topicos.all()), "fixada": n.fixada,
        "criado_em": _iso(n.criado_em), "atualizado_em": _iso(n.atualizado_em),
    } for n in notas]
    cartoes_qs = Cartao.objects.filter(usuario=usuario).select_related(
        "registro", "colecao").prefetch_related("topicos").order_by("criado_em", "id")
    if not completo:
        cartoes_qs = cartoes_qs.filter(Q(registro_id__in=ids_registros)
                                      | Q(colecao_id__in=ids_colecoes))
    cartoes_exportados = [{
        "frente": c.frente, "verso": c.verso, "exemplo": c.exemplo,
        "referencia": c.referencia,
        "item": ref.get(c.registro.item_id) if c.registro_id in ids_registros else None,
        **({"_colecao": c.colecao.nome} if c.colecao_id in ids_colecoes else {}),
        "topicos": sorted(t.nome for t in c.topicos.all()),
        **({"caixa": c.caixa, "proxima_revisao": _iso(c.proxima_revisao),
           "revisado_em": _iso(c.revisado_em)} if completo and
           (c.proxima_revisao or c.revisado_em) else {}),
    } for c in cartoes_qs]
    anuais = list(MetaAnual.objects.filter(usuario=usuario).exclude(tipo=TipoItem.PRATICA)
                  .order_by("ano", "tipo").values("ano", "tipo", "quantidade")) if completo else []
    return {
        # O Flutter 1.0 só lê as extensões quando reconhece o marcador nativo.
        **({"_cotidia_offline": 1, "_anotacoes": notas_exportadas}
           if notas_exportadas or any(r.producao for r in registros)
           or (completo and perfil.nome_autor_producao)
           or anuais or any("_colecao" in c for c in cartoes_exportados) else {}),
        **({"_metas_anuais": anuais} if anuais else {}),
        **({"_autor_local": perfil.nome_autor_producao}
           if completo and perfil.nome_autor_producao else {}),
        "formato": FORMATO, "versao": VERSAO, "exportado_em": timezone.now().isoformat(),
        "usuario": usuario.username,
        "escopo": "tudo" if completo else "colecoes",
        "perfil": {"nome": usuario.get_full_name(), "bio": perfil.bio,
                   "interesses": perfil.interesses,
                   "visibilidade_padrao": perfil.visibilidade_padrao} if completo else None,
        "meta": {"tipo": meta.tipo, "valor": meta.valor} if (meta and completo) else None,
        "metas_recorte": _metas_recorte(usuario) if completo else [],
        "seguindo": sorted(Seguir.objects.filter(seguidor=usuario)
                           .values_list("seguido__username", flat=True)) if completo else [],
        "itens": itens,
        "registros": [{
            "item": ref[r.item_id], "status": r.status, "avaliacao": r.avaliacao,
            "notas": r.notas, "visibilidade": r.visibilidade,
            "topicos": sorted(t.nome for t in r.topicos.all()),
            "posicao": r.posicao, "total": r.total, "medida": r.medida,
            "iniciado_em": _iso(r.iniciado_em), "concluido_em": _iso(r.concluido_em),
            "arquivado": r.arquivado, "meta_semanal": r.meta_semanal,
            "producao": r.producao,
            **({"_etapa_producao": r.etapa_producao} if r.producao else {}),
            "terminar_ate": _iso(r.terminar_ate),
            "criado_em": _iso(r.criado_em), "atualizado_em": _iso(r.atualizado_em),
        } for r in registros],
        "sessoes": [{"item": ref[s.registro.item_id], "data": s.data.isoformat(),
                     "minutos": s.minutos, "nota": s.nota, "posicao": s.posicao,
                     "inicio": _iso(s.inicio)}
                    for s in Sessao.objects.filter(usuario=usuario, registro__in=registros)
                    .select_related("registro").order_by("data", "id")],
        "colecoes": colecoes,
        # Consultas (ADR 0128): só as que têm as duas pontas neste arquivo (ou o link solto).
        "consultas": [{"de": ref[c.de.item_id],
                       "para": ref[c.para.item_id] if c.para_id else None,
                       "url": c.url, "titulo": c.titulo, "nota": c.nota,
                       "criada_em": _iso(c.criada_em)}
                      for c in Consulta.objects.filter(usuario=usuario, de__in=registros)
                      .select_related("de", "para").order_by("criada_em", "id")
                      if c.para_id is None or c.para.item_id in ref],
        "cartoes": cartoes_exportados,
    }


def exportar_texto(usuario, colecao_ids: list[int] | None = None) -> str:
    return json.dumps(exportar(usuario, colecao_ids), ensure_ascii=False, indent=2)


# --- Validação --------------------------------------------------------------


def _texto(d: dict, campo: str, maximo: int, onde: str, obrigatorio=False) -> str:
    valor = d.get(campo) or ""
    if not isinstance(valor, str):
        raise ArquivoInvalido(f"{onde}: '{campo}' deve ser texto")
    valor = valor.strip() if maximo <= 1000 else valor
    if len(valor) > maximo:
        raise ArquivoInvalido(f"{onde}: '{campo}' passa de {maximo} caracteres")
    if obrigatorio and not valor.strip():
        raise ArquivoInvalido(f"{onde}: '{campo}' é obrigatório")
    return valor


def _escolha(d: dict, campo: str, opcoes, padrao: str, onde: str) -> str:
    valor = d.get(campo) or padrao
    if valor not in opcoes.values:
        raise ArquivoInvalido(f"{onde}: '{campo}' com valor desconhecido ({valor!r})")
    return valor


def _inteiro(d: dict, campo: str, minimo: int, maximo: int, onde: str) -> int | None:
    valor = d.get(campo)
    if valor is None:
        return None
    if not isinstance(valor, int) or isinstance(valor, bool) or not minimo <= valor <= maximo:
        raise ArquivoInvalido(f"{onde}: '{campo}' deve ser um inteiro entre {minimo} e {maximo}")
    return valor


def _lista(d: dict, campo: str, onde: str) -> list:
    valor = d.get(campo) or []
    if not isinstance(valor, list):
        raise ArquivoInvalido(f"{onde}: '{campo}' deve ser uma lista")
    if len(valor) > LIMITE_ITENS:
        raise ArquivoInvalido(f"{onde}: '{campo}' tem elementos demais")
    for x in valor:
        if not isinstance(x, (dict, str)):
            raise ArquivoInvalido(f"{onde}: '{campo}' tem elementos inválidos")
    return valor


def _momento(valor, onde: str) -> dt.datetime | None:
    if not valor:
        return None
    try:
        m = dt.datetime.fromisoformat(str(valor))
    except ValueError:
        raise ArquivoInvalido(f"{onde}: data inválida ({valor!r})") from None
    if timezone.is_naive(m):
        m = timezone.make_aware(m, dt.UTC)
    return min(m, timezone.now())


def _data(valor, onde: str) -> dt.date | None:
    if not valor:
        return None
    try:
        return min(dt.date.fromisoformat(str(valor)[:10]), timezone.localdate())
    except ValueError:
        raise ArquivoInvalido(f"{onde}: data inválida ({valor!r})") from None


def _prazo(valor, onde: str) -> dt.date | None:
    """Meta de prazo (ADR 0107): data futura, então sem o limite de hoje de _data."""
    if not valor:
        return None
    try:
        return dt.date.fromisoformat(str(valor)[:10])
    except ValueError:
        raise ArquivoInvalido(f"{onde}: data inválida ({valor!r})") from None


def ler(conteudo: bytes | str) -> dict:
    if len(conteudo) > TAMANHO_MAXIMO:
        raise ArquivoInvalido("o arquivo passa de 5 MB")
    try:
        dados = json.loads(conteudo)
    except (ValueError, UnicodeDecodeError):
        raise ArquivoInvalido("não é um arquivo JSON válido") from None
    if not isinstance(dados, dict) or dados.get("formato") != FORMATO:
        raise ArquivoInvalido("não é uma exportação do Cotidia")
    if dados.get("versao") != VERSAO:
        raise ArquivoInvalido(f"versão {dados.get('versao')!r} não suportada")
    return dados


# --- Importação -------------------------------------------------------------


@dataclass
class Resumo:
    itens_novos: int = 0
    registros_novos: int = 0
    registros_existentes: int = 0
    sessoes_novas: int = 0
    colecoes_novas: int = 0
    colecoes_mescladas: int = 0
    entradas_novas: int = 0
    consultas_novas: int = 0
    cartoes_novos: int = 0
    cartoes_existentes: int = 0
    anotacoes_novas: int = 0
    anotacoes_existentes: int = 0
    pessoas_seguidas: int = 0
    metas_anuais_novas: int = 0
    autor_producao_importado: bool = False
    capas_novas: int = 0
    capas_preservadas: int = 0
    mapa_registros: dict[str, int] = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)
    # Alguns títulos dos itens novos na lista, para a prévia (ADR 0132).
    titulos: list[str] = field(default_factory=list)

    @property
    def vazio(self) -> bool:
        return not any((self.registros_novos, self.sessoes_novas, self.colecoes_novas,
                        self.entradas_novas, self.consultas_novas, self.cartoes_novos,
                        self.anotacoes_novas, self.pessoas_seguidas, self.capas_novas,
                        self.autor_producao_importado, self.metas_anuais_novas))


def _achar_item(usuario, doi: str | None, url: str, titulo: str) -> Item | None:
    if doi:
        return Item.objects.filter(doi=doi).first()
    if url:
        achado = Item.objects.filter(doi__isnull=True, url=url).first()
        if achado:
            return achado
    return Item.objects.filter(criado_por=usuario, doi__isnull=True, url=url,
                               titulo__iexact=titulo).first()


def _achar_por_titulo(usuario, titulo: str, autores: list) -> Item | None:
    """Arquivos de outros apps (ADR 0132): sem DOI nem ISBN, a obra é a do catálogo com o
    mesmo título e o mesmo sobrenome do primeiro autor, entre as que a pessoa pode ver.
    Sem esse filtro, a prévia contava se outra pessoa tinha aquele título na lista privada,
    e a importação dava a obra a quem chutou o título (avaliação de segurança de 25/12/2026)."""
    primeiro = autores[0] if autores else None
    sobrenome = primeiro.get("sobrenome", "") if isinstance(primeiro, dict) else ""
    if not sobrenome.strip():
        return None
    qs = Item.objects.filter(titulo__iexact=titulo.strip(), autorias__ordem=0,
                             autorias__autor__sobrenome__iexact=sobrenome.strip())
    visiveis = catalogo.itens_visiveis(qs, usuario).values("id")
    return (qs.filter(Q(id__in=visiveis) | Q(criado_por=usuario)).distinct()
            .order_by("id").first())


def _importar_item(usuario, d: dict, n: int, resumo: Resumo, por_titulo: bool = False) -> Item:
    onde = f"item {n}"
    titulo = _texto(d, "titulo", 500, onde, obrigatorio=True)
    url = _texto(d, "url", 1000, onde)
    if url and not url.lower().startswith(("http://", "https://")):
        raise ArquivoInvalido(f"{onde}: URL deve começar com http:// ou https://")
    doi = crossref.normalizar_doi(_texto(d, "doi", 200, onde)) or None
    codigo_isbn = normalizar_isbn(_texto(d, "isbn", 20, onde)) if d.get("isbn") else None
    existente = (Item.objects.filter(isbn=codigo_isbn).first() if codigo_isbn else None) \
        or _achar_item(usuario, doi, url, titulo)
    if existente is None and por_titulo and not doi and not codigo_isbn:
        existente = _achar_por_titulo(usuario, titulo, _lista(d, "autores", onde))
    if existente:
        return existente
    grau = d.get("grau") if d.get("grau") in ("mestrado", "doutorado") else ""
    if d.get("tipo") == "dissertacao":  # arquivos de antes da fusão (ADR 0032)
        d = {**d, "tipo": TipoItem.TESE}
        grau = grau or "mestrado"
    item = Item(
        grau=grau,
        titulo=titulo, tipo=_escolha(d, "tipo", TipoItem, TipoItem.OUTRO, onde),
        ano=_inteiro(d, "ano", 1, 3000, onde), doi=doi, url=url, criado_por=usuario,
        isbn=codigo_isbn, paginas_total=_inteiro(d, "paginas_total", 1, 100_000, onde),
        titulo_obra=_texto(d, "titulo_obra", 500, onde),
        volume=_texto(d, "volume", 30, onde), numero=_texto(d, "numero", 30, onde),
        paginas=_texto(d, "paginas", 30, onde), edicao=_texto(d, "edicao", 30, onde),
    )
    for campo in ("onde", "editora"):
        v = d.get(campo)
        if isinstance(v, dict):
            setattr(item, campo, catalogo.obter_ou_criar_veiculo(
                usuario, _texto(v, "nome", 300, onde),
                _escolha(v, "categoria", CategoriaVeiculo, CategoriaVeiculo.PLATAFORMA, onde)))
    item.save()
    autores = []
    for a in _lista(d, "autores", onde)[:200]:
        if isinstance(a, dict):
            autores.append((_texto(a, "nome", 200, onde), _texto(a, "sobrenome", 200, onde)))
        else:
            autores.append(a[:400])
    catalogo.definir_autores(usuario, item, autores)
    resumo.itens_novos += 1
    return item


def _visibilidade(d: dict, manter: bool, onde: str) -> str:
    valor = _escolha(d, "visibilidade", Visibilidade, Visibilidade.PRIVADO, onde)
    return valor if manter else Visibilidade.PRIVADO


def _aplicar(usuario, dados: dict, manter_visibilidade: bool) -> Resumo:
    resumo = Resumo()
    # Arquivo convertido de outro app (ADR 0132): também casa obras pelo título e autor.
    outro_app = dados.get("origem") not in (None, "", "json")
    resumo.avisos.extend(a for a in _lista(dados, "avisos", "arquivo")[:20]
                         if isinstance(a, str))
    itens = _lista(dados, "itens", "arquivo")
    por_ref: dict[str, Item] = {}
    for n, d in enumerate(itens, 1):
        if not isinstance(d, dict):
            raise ArquivoInvalido(f"item {n}: formato inválido")
        ref = _texto(d, "ref", 50, f"item {n}", obrigatorio=True)
        if ref in por_ref:
            raise ArquivoInvalido(f"item {n}: referência duplicada")
        por_ref[ref] = _importar_item(usuario, d, n, resumo, por_titulo=outro_app)

    def item_de(d: dict, onde: str) -> Item:
        ref = d.get("item")
        if not isinstance(ref, str) or ref not in por_ref:
            raise ArquivoInvalido(f"{onde}: referência a item inexistente ({ref!r})")
        return por_ref[ref]

    registros: dict[int, Registro] = {}
    for n, d in enumerate(_lista(dados, "registros", "arquivo"), 1):
        onde = f"registro {n}"
        if not isinstance(d, dict):
            raise ArquivoInvalido(f"{onde}: formato inválido")
        item = item_de(d, onde)
        r = Registro.objects.filter(usuario=usuario, item=item).first()
        if r:
            resumo.registros_existentes += 1
        else:
            if d.get("status") == "abandonado":  # arquivos de antes do ADR 0040
                d = {**d, "status": Status.PAUSADO, "arquivado": True}
            r = Registro.objects.create(
                usuario=usuario, item=item,
                status=_escolha(d, "status", Status, Status.QUERO_ESTUDAR, onde),
                avaliacao=_inteiro(d, "avaliacao", 0, 5, onde),
                notas=_texto(d, "notas", 100_000, onde),
                visibilidade=_visibilidade(d, manter_visibilidade, onde),
                posicao=_inteiro(d, "posicao", 0, 1_000_000, onde),
                medida=_escolha(d, "medida", Medida, Medida.PADRAO, onde),
                total=_inteiro(d, "total", 1, 1_000_000, onde),
                iniciado_em=_data(d.get("iniciado_em"), onde),
                concluido_em=_data(d.get("concluido_em"), onde),
                arquivado=d.get("arquivado") is True,
                producao=d.get("producao") is True,
                etapa_producao=(
                    d["_etapa_producao"]
                    if d.get("producao") is True
                    and d.get("_etapa_producao") in EtapaProducao.values
                    else EtapaProducao.INDEFINIDA
                ),
                meta_semanal=d["meta_semanal"] if d.get("meta_semanal") in range(1, 8) else None,
                terminar_ate=_prazo(d.get("terminar_ate"), onde),
            )
            definir_topicos(r, [t[:80] for t in _lista(d, "topicos", onde)[:50]
                                if isinstance(t, str)])
            # Mantém as datas originais: o item não "sobe" no feed como se fosse novo.
            criado = _momento(d.get("criado_em"), onde)
            atualizado = _momento(d.get("atualizado_em"), onde) or criado
            if criado or atualizado:
                Registro.objects.filter(pk=r.pk).update(
                    criado_em=criado or r.criado_em, atualizado_em=atualizado or r.atualizado_em)
            resumo.registros_novos += 1
            if len(resumo.titulos) < 8:
                resumo.titulos.append(item.titulo)
        registros[item.id] = r
        resumo.mapa_registros[d["item"]] = r.pk

    def registro_de(d: dict, onde: str) -> Registro:
        item = item_de(d, onde)
        if item.id not in registros:
            registros[item.id] = Registro.objects.get_or_create(usuario=usuario, item=item)[0]
        resumo.mapa_registros[d["item"]] = registros[item.id].pk
        return registros[item.id]

    for n, d in enumerate(_lista(dados, "sessoes", "arquivo"), 1):
        onde = f"sessão {n}"
        if not isinstance(d, dict):
            raise ArquivoInvalido(f"{onde}: formato inválido")
        r = registro_de(d, onde)
        try:
            data = dt.date.fromisoformat(str(d.get("data")))
        except ValueError:
            raise ArquivoInvalido(f"{onde}: data inválida") from None
        minutos = _inteiro(d, "minutos", 1, 1440, onde)
        if minutos is None:
            raise ArquivoInvalido(f"{onde}: 'minutos' é obrigatório")
        nota = _texto(d, "nota", 2000, onde)
        try:
            inicio = dt.datetime.fromisoformat(d["inicio"]) if d.get("inicio") else None
        except (TypeError, ValueError):
            inicio = None
        _, criada = Sessao.objects.get_or_create(
            usuario=usuario, registro=r, data=data, minutos=minutos, nota=nota,
            defaults={"posicao": _inteiro(d, "posicao", 0, 1_000_000, onde), "inicio": inicio})
        resumo.sessoes_novas += criada

    colecoes_importadas = {}
    for n, d in enumerate(_lista(dados, "colecoes", "arquivo"), 1):
        onde = f"coleção {n}"
        if not isinstance(d, dict):
            raise ArquivoInvalido(f"{onde}: formato inválido")
        nome = _texto(d, "nome", 200, onde, obrigatorio=True)
        c = Colecao.objects.filter(usuario=usuario, nome__iexact=nome).first()
        if c:
            resumo.colecoes_mescladas += 1
        else:
            c = Colecao.objects.create(
                usuario=usuario, nome=nome, descricao=_texto(d, "descricao", 20_000, onde),
                visibilidade=_visibilidade(d, manter_visibilidade, onde))
            resumo.colecoes_novas += 1
        colecoes_importadas[nome.casefold()] = c
        secoes = {s.nome.lower(): s for s in c.secoes.all()}
        for s in _lista(d, "secoes", onde)[:500]:
            if not isinstance(s, dict):
                continue
            nome_secao = _texto(s, "nome", 200, onde, obrigatorio=True)
            ate = _prazo(s.get("ate"), onde)  # marco (ADR 0127): data futura ou passada
            if nome_secao.lower() not in secoes:
                secoes[nome_secao.lower()] = Secao.objects.create(
                    colecao=c, nome=nome_secao, ordem=len(secoes), ate=ate)
            elif ate and secoes[nome_secao.lower()].ate is None:
                secoes[nome_secao.lower()].ate = ate
                secoes[nome_secao.lower()].save(update_fields=["ate"])
        ja = set(c.entradas.values_list("registro_id", flat=True))
        for e in _lista(d, "entradas", onde):
            if not isinstance(e, dict):
                continue
            r = registro_de(e, onde)
            if r.id in ja:
                continue
            nome_secao = e.get("secao")
            secao = secoes.get(nome_secao.lower()) if isinstance(nome_secao, str) else None
            nota = _texto(e, "nota", 20_000, onde)
            # Arquivos de antes da ADR 0059: a situação no projeto vira uma linha da nota.
            antiga = SITUACOES_ANTIGAS.get(e.get("situacao"))
            if antiga:
                nota = f"Situação no projeto: {antiga}." + (f"\n\n{nota}" if nota else "")
            Entrada.objects.create(
                colecao=c, registro=r, secao=secao,
                ordem=_inteiro(e, "ordem", 0, 1_000_000, onde) or 0, nota=nota)
            ja.add(r.id)
            resumo.entradas_novas += 1

    for n, d in enumerate(_lista(dados, "consultas", "arquivo")[:5000], 1):
        onde = f"consulta {n}"
        if not isinstance(d, dict):
            continue
        de = registro_de({"item": d.get("de")}, onde)
        nota = _texto(d, "nota", 300, onde)
        if d.get("para"):
            para = registro_de({"item": d.get("para")}, onde)
            if para.pk == de.pk:
                continue
            _, criada = Consulta.objects.get_or_create(usuario=usuario, de=de, para=para,
                                                      defaults={"nota": nota})
        else:
            url = _texto(d, "url", 1000, onde)
            if not url.startswith(("https://", "http://")):
                continue
            _, criada = Consulta.objects.get_or_create(
                usuario=usuario, de=de, para=None, url=url,
                defaults={"titulo": _texto(d, "titulo", 300, onde) or url, "nota": nota})
        resumo.consultas_novas += criada

    for n, d in enumerate(_lista(dados, "_anotacoes", "arquivo"), 1):
        onde = f"anotação {n}"
        if not isinstance(d, dict):
            raise ArquivoInvalido(f"{onde}: formato inválido")
        id_portatil = _texto(d, "_id_local", 100, onde, obrigatorio=True)
        if not re.fullmatch(r"[a-zA-Z0-9:_-]+", id_portatil):
            raise ArquivoInvalido(f"{onde}: identificador inválido")
        titulo = _texto(d, "titulo", 200, onde)
        texto = _texto(d, "texto", 50_000, onde)
        if not titulo and not texto.strip():
            raise ArquivoInvalido(f"{onde}: sem conteúdo")
        topicos = _lista(d, "topicos", onde)
        if len(topicos) > 30 or any(not isinstance(t, str) or len(t) > 80 for t in topicos):
            raise ArquivoInvalido(f"{onde}: tópicos inválidos")
        fixada = d.get("fixada", False)
        if not isinstance(fixada, bool):
            raise ArquivoInvalido(f"{onde}: fixada deve ser verdadeiro ou falso")
        item = d.get("item")
        if item is not None and not isinstance(item, str):
            raise ArquivoInvalido(f"{onde}: item inválido")
        registro = registro_de(d, onde) if item is not None else None
        nome_colecao = d.get("colecao")
        colecao = None
        if nome_colecao is not None:
            if not isinstance(nome_colecao, str):
                raise ArquivoInvalido(f"{onde}: coleção inválida")
            colecao = colecoes_importadas.get(nome_colecao.strip().casefold())
            if colecao is None:
                raise ArquivoInvalido(f"{onde}: coleção não encontrada no arquivo")
        criado = _momento(d.get("criado_em"), onde)
        atualizado = _momento(d.get("atualizado_em"), onde) or criado
        nota, nova = Anotacao.objects.get_or_create(
            usuario=usuario, id_portatil=id_portatil,
            defaults={"titulo": titulo, "texto": texto, "registro": registro,
                      "colecao": colecao, "fixada": fixada})
        if nova:
            anotacoes.definir_topicos(nota, topicos)
            if criado or atualizado:
                Anotacao.objects.filter(pk=nota.pk).update(
                    criado_em=criado or nota.criado_em,
                    atualizado_em=atualizado or nota.atualizado_em)
        resumo.anotacoes_novas += nova
        resumo.anotacoes_existentes += not nova

    from .cartoes import guardar as guardar_cartao

    for n, d in enumerate(_lista(dados, "cartoes", "arquivo"), 1):
        onde = f"cartão {n}"
        if not isinstance(d, dict):
            raise ArquivoInvalido(f"{onde}: formato inválido")
        frente = _texto(d, "frente", 500, onde, obrigatorio=True)
        r = registro_de(d, onde) if d.get("item") else None
        colecao = None
        if dados.get("_cotidia_offline") == 1 and d.get("_colecao") is not None:
            nome = _texto(d, "_colecao", 200, onde, obrigatorio=True)
            colecao = colecoes_importadas.get(nome.casefold())
            if colecao is None:
                raise ArquivoInvalido(f"{onde}: coleção não encontrada no arquivo")
        res = guardar_cartao(usuario, frente, _texto(d, "verso", 5000, onde),
                             _texto(d, "exemplo", 5000, onde),
                             registro_id=r.id if r else None,
                             colecao_id=colecao.id if colecao else None,
                             referencia=_texto(d, "referencia", 100, onde),
                             topicos=[t[:80] for t in _lista(d, "topicos", onde)[:50]
                                      if isinstance(t, str)])
        resumo.cartoes_novos += res.criado
        resumo.cartoes_existentes += not res.criado
        if res.criado and d.get("revisado_em"):
            Cartao.objects.filter(pk=res.cartao.pk).update(
                revisado_em=_momento(d["revisado_em"], onde))
        if res.criado and isinstance(d.get("caixa"), int) and isinstance(
                d.get("proxima_revisao"), str):
            from datetime import date

            try:
                proxima = date.fromisoformat(d["proxima_revisao"][:10])
            except ValueError:
                proxima = None
            if proxima:
                Cartao.objects.filter(pk=res.cartao.pk).update(
                    caixa=max(0, min(d["caixa"], 6)), proxima_revisao=proxima)

    perfil = perfil_de(usuario)
    if dados.get("_cotidia_offline") == 1 and not perfil.nome_autor_producao:
        nome = _texto(dados, "_autor_local", 200, "arquivo")
        if nome:
            try:
                perfil.nome_autor_producao = producoes.validar_nome(nome)
            except ErroDominio as exc:
                raise ArquivoInvalido(str(exc)) from exc
            perfil.save(update_fields=["nome_autor_producao"])
            resumo.autor_producao_importado = True
    p = dados.get("perfil")
    if isinstance(p, dict):
        # Só preenche o que está em branco.
        perfil.bio = perfil.bio or _texto(p, "bio", 300, "perfil")
        perfil.interesses = perfil.interesses or _texto(p, "interesses", 300, "perfil")
        perfil.save(update_fields=["bio", "interesses"])
    m = dados.get("meta")
    if isinstance(m, dict) and not MetaEstudo.objects.filter(usuario=usuario).exists():
        MetaEstudo.objects.create(
            usuario=usuario, tipo=_escolha(m, "tipo", TipoMeta, TipoMeta.DIAS, "meta"),
            valor=_inteiro(m, "valor", 1, 10080, "meta") or 4)

    _importar_metas_recorte(usuario, dados)
    if dados.get("_cotidia_offline") == 1:
        for n, d in enumerate(_lista(dados, "_metas_anuais", "arquivo"), 1):
            onde = f"meta anual {n}"
            if not isinstance(d, dict):
                raise ArquivoInvalido(f"{onde}: formato inválido")
            ano = _inteiro(d, "ano", 2000, 2100, onde)
            quantidade = _inteiro(d, "quantidade", 1, 1000, onde)
            tipo = d.get("tipo", "")
            if tipo not in ("", *TipoItem.values) or tipo == TipoItem.PRATICA:
                raise ArquivoInvalido(f"{onde}: tipo inválido")
            if ano is None or quantidade is None:
                raise ArquivoInvalido(f"{onde}: ano e quantidade são obrigatórios")
            _, criada = MetaAnual.objects.get_or_create(
                usuario=usuario, ano=ano, tipo=tipo, defaults={"quantidade": quantidade})
            resumo.metas_anuais_novas += criada

    Usuario = get_user_model()
    for nome in _lista(dados, "seguindo", "arquivo")[:5000]:
        if not isinstance(nome, str) or nome == usuario.username:
            continue
        alvo = Usuario.objects.filter(username=nome).first()
        if alvo is None:
            resumo.avisos.append(f"@{nome} não existe nesta instalação")
            continue
        _, criado = Seguir.objects.get_or_create(seguidor=usuario, seguido=alvo)
        resumo.pessoas_seguidas += criado
    return resumo


def importar(usuario, dados: dict, *, manter_visibilidade: bool = False,
             confirmar: bool = True) -> Resumo:
    """Tudo ou nada. Com confirmar=False, faz a importação e desfaz (é a prévia)."""
    with transaction.atomic():
        resumo = _aplicar(usuario, dados, manter_visibilidade)
        if not confirmar:
            transaction.set_rollback(True)
    return resumo


def _metas_recorte(usuario) -> list[dict]:
    """Metas por tipo ou coleção (ADR 0047); a coleção vai pelo nome."""
    nomes = dict(Colecao.objects.filter(usuario=usuario).values_list("id", "nome"))
    saida = []
    for m in MetaRecorte.objects.filter(usuario=usuario):
        tipo, _, chave = m.recorte.partition(":")
        if tipo == "t":
            saida.append({"tipo_item": chave, "tipo": m.tipo, "valor": m.valor})
        elif tipo == "c" and chave.isdigit() and int(chave) in nomes:
            saida.append({"colecao": nomes[int(chave)], "tipo": m.tipo, "valor": m.valor})
    return saida


def _importar_metas_recorte(usuario, dados: dict) -> None:
    """Só cria as que faltam; não troca metas que já existem aqui."""
    lista = dados.get("metas_recorte")
    if not isinstance(lista, list):
        return
    for n, d in enumerate(lista[:20], 1):
        onde = f"meta {n}"
        if not isinstance(d, dict):
            continue
        if d.get("tipo_item") in TipoItem.values:
            recorte = f"t:{d['tipo_item']}"
        elif isinstance(d.get("colecao"), str):
            c = Colecao.objects.filter(usuario=usuario, nome__iexact=d["colecao"]).first()
            if c is None:
                continue
            recorte = f"c:{c.id}"
        else:
            continue
        if MetaRecorte.objects.filter(usuario=usuario).count() >= 5:
            break
        valor = _inteiro(d, "valor", 1, 10080, onde)
        if valor:
            MetaRecorte.objects.get_or_create(
                usuario=usuario, recorte=recorte,
                defaults={"tipo": _escolha(d, "tipo", TipoMeta, TipoMeta.DIAS, onde),
                          "valor": valor})
