"""Importar em lote de outros apps (ADR 0132).

Cada formato vira, aqui, o mesmo pacote do backup JSON (ADR 0018), e a gravação é a de
`portabilidade.importar`: prévia antes, tudo ou nada, só acrescenta. Nada do arquivo é
executado e nada é buscado na internet; as referências e as capas chegam depois, como
para qualquer item.

Formatos: BibTeX e RIS (Zotero, Mendeley, JabRef), CSV do Goodreads e do StoryGraph e
cartões do Anki exportados como texto ("Notas em texto simples")."""

from __future__ import annotations

import csv
import datetime as dt
import html
import io
import re
import unicodedata

from . import crossref
from .isbn import normalizar_isbn
from .models import Status, TipoItem
from .portabilidade import FORMATO, LIMITE_ITENS, TAMANHO_MAXIMO, VERSAO, ArquivoInvalido
from .portabilidade import ler as ler_json

NOMES = {
    "json": "Backup do Cotidia",
    "bibtex": "Arquivo em BibTeX (Zotero, Mendeley, JabRef)",
    "ris": "Arquivo em RIS (Zotero, Mendeley)",
    "goodreads": "Exportação do Goodreads",
    "storygraph": "Exportação do StoryGraph",
    "anki": "Cartões do Anki em texto",
}
# Formatos sem status próprio: a pessoa escolhe com que status as obras entram.
SEM_STATUS = ("bibtex", "ris")
MAX_TOPICOS = 20


# --- Entrada -----------------------------------------------------------------


def decodificar(conteudo: bytes | str) -> str:
    if isinstance(conteudo, str):
        return conteudo
    if len(conteudo) > TAMANHO_MAXIMO:
        raise ArquivoInvalido("o arquivo passa de 5 MB")
    try:
        return conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        # BibTeX antigos (JabRef, Mendeley no Windows) às vezes vêm em Latin-1.
        return conteudo.decode("latin-1")


def detectar(texto: str) -> str:
    inicio = texto.lstrip("\ufeff \t\r\n")
    if inicio.startswith("{"):
        return "json"
    if re.search(r"^\s*@\s*[A-Za-z]+\s*[{(]", texto, re.M):
        return "bibtex"
    if re.search(r"^TY  - ", texto, re.M):
        return "ris"
    primeira = next((linha for linha in texto.splitlines() if linha.strip()), "")
    if "Exclusive Shelf" in primeira and "Title" in primeira:
        return "goodreads"
    if "Read Status" in primeira and "Title" in primeira:
        return "storygraph"
    if primeira.startswith("#separator") or primeira.startswith("#html") or "\t" in primeira:
        return "anki"
    raise ArquivoInvalido(
        "não reconheci o formato. Aceito o backup do Cotidia (.json), BibTeX (.bib), RIS "
        "(.ris), o CSV do Goodreads ou do StoryGraph e cartões do Anki exportados em texto")


def ler(conteudo: bytes | str) -> tuple[str, dict]:
    """Devolve (formato, pacote no formato do backup)."""
    texto = decodificar(conteudo)
    if len(texto) > TAMANHO_MAXIMO:
        raise ArquivoInvalido("o arquivo passa de 5 MB")
    formato = detectar(texto)
    if formato == "json":
        return formato, ler_json(texto)
    dados = {"bibtex": de_bibtex, "ris": de_ris, "goodreads": de_goodreads,
             "storygraph": de_storygraph, "anki": de_anki}[formato](texto)
    if not dados["itens"] and not dados["cartoes"]:
        raise ArquivoInvalido(f"o arquivo ({NOMES[formato]}) não tem nada que eu consiga ler")
    return formato, dados


def com_status(dados: dict, status: str) -> dict:
    """Para BibTeX e RIS: o status escolhido pela pessoa para todas as obras."""
    if status not in Status.values:
        return dados
    # Sem data de conclusão: o arquivo não diz quando, e uma data inventada contaria nas
    # metas do ano.
    return {**dados, "registros": [{**r, "status": status} for r in dados["registros"]]}


# --- Pacote --------------------------------------------------------------------


class _Pacote:
    """Monta o pacote e junta repetições dentro do próprio arquivo."""

    def __init__(self):
        self.itens: list[dict] = []
        self.registros: list[dict] = []
        self.cartoes: list[dict] = []
        self.avisos: list[str] = []
        self._vistos: set[str] = set()
        self.repetidos = 0

    def _chaves(self, item: dict) -> list[str]:
        # Com DOI ou ISBN, vale só ele: um preprint e o artigo publicado têm o mesmo título
        # e DOIs diferentes, e são duas obras.
        if item.get("doi"):
            return ["doi:" + item["doi"]]
        if item.get("isbn"):
            return ["isbn:" + item["isbn"]]
        primeiro = item.get("autores")[0]["sobrenome"] if item.get("autores") else ""
        return ["titulo:" + _chave(item["titulo"]) + "|" + _chave(primeiro)]

    def adicionar(self, item: dict, registro: dict) -> None:
        if len(self.itens) >= LIMITE_ITENS:
            raise ArquivoInvalido(f"o arquivo passa de {LIMITE_ITENS} obras")
        chaves = self._chaves(item)
        if any(c in self._vistos for c in chaves):
            self.repetidos += 1
            return
        self._vistos.update(chaves)
        ref = f"i{len(self.itens) + 1}"
        self.itens.append({**{k: v for k, v in item.items() if v not in (None, "", [])},
                           "ref": ref})
        self.registros.append({**{k: v for k, v in registro.items() if v not in (None, "", [])},
                               "item": ref})

    def pacote(self, nome: str) -> dict:
        if self.repetidos:
            self.avisos.append(_contagem(self.repetidos, "obra repetida no arquivo entra",
                                         "obras repetidas no arquivo entram") + " uma vez só.")
        return {"formato": FORMATO, "versao": VERSAO, "origem": nome, "itens": self.itens,
                "registros": self.registros, "cartoes": self.cartoes, "avisos": self.avisos}


def _limite_de_entradas(n: int) -> None:
    """Entradas sem título também contam: antes elas não entravam no limite de obras."""
    if n > LIMITE_ITENS:
        raise ArquivoInvalido(f"o arquivo passa de {LIMITE_ITENS} entradas")


def _contagem(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def _chave(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^\w]+", " ", t).split())


def _corta(texto: str, maximo: int) -> str:
    texto = (texto or "").strip()
    return texto[:maximo].rstrip()


def _ano(texto: str) -> int | None:
    m = re.search(r"\b(1[5-9]\d\d|20\d\d|21\d\d)\b", texto or "")
    return int(m.group(1)) if m else None


def _paginas(texto: str) -> int | None:
    m = re.fullmatch(r"\s*(\d{1,6})\s*", texto or "")
    n = int(m.group(1)) if m else 0
    return n if 1 <= n <= 100_000 else None


def _data_barra(texto: str) -> str | None:
    """'2023/05/14' ou '2023-05-14' → '2023-05-14'; o resto → None."""
    m = re.search(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", texto or "")
    if not m:
        return None
    try:
        return dt.date(*map(int, m.groups())).isoformat()
    except ValueError:
        return None


def _topicos(nomes) -> list[str]:
    vistos, saida = set(), []
    for n in nomes:
        n = " ".join(str(n).replace("_", " ").replace("-", " ").split()).lower()[:80]
        if n and n not in vistos:
            vistos.add(n)
            saida.append(n)
    return saida[:MAX_TOPICOS]


def _autor(texto: str) -> dict | None:
    """'Câmara, Gilberto' ou 'Gilberto Câmara' → nome e sobrenome."""
    texto = " ".join(texto.replace("{", "").replace("}", "").split())
    if not texto or texto.lower() in ("others", "et al.", "et al"):
        return None
    if "," in texto:
        sobrenome, nome = (p.strip() for p in texto.split(",", 1))
    else:
        partes = texto.rsplit(" ", 1)
        nome, sobrenome = (partes[0], partes[1]) if len(partes) == 2 else ("", partes[0])
    return {"nome": nome[:200], "sobrenome": sobrenome[:200]}


def _autores(nomes) -> list[dict]:
    return [a for a in (_autor(n) for n in nomes) if a][:200]


def _html_para_texto(texto: str) -> str:
    t = re.sub(r"\[sound:[^\]]*\]", "", texto or "")
    t = re.sub(r"<img[^>]*>", "", t, flags=re.I)
    t = re.sub(r"<\s*br\s*/?\s*>", "\n", t, flags=re.I)
    t = re.sub(r"</\s*(div|p|li|tr|h\d)\s*>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t).replace("\xa0", " ")
    return "\n".join(linha.rstrip() for linha in t.strip().splitlines()).strip()


def _item(tipo, titulo, *, autores=(), ano=None, doi="", isbn="", url="", onde=None,
          editora=None, titulo_obra="", volume="", numero="", paginas="", edicao="",
          paginas_total=None, grau="") -> dict:
    url = url.strip() if url and url.strip().lower().startswith(("http://", "https://")) else ""
    return {
        "tipo": tipo, "titulo": _corta(titulo, 500), "autores": list(autores), "ano": ano,
        "doi": crossref.normalizar_doi(doi or "") or "", "isbn": normalizar_isbn(isbn or "") or "",
        "url": url[:1000] if len(url) <= 1000 else "", "grau": grau,
        "onde": onde, "editora": editora, "titulo_obra": _corta(titulo_obra, 500),
        "volume": _corta(volume, 30), "numero": _corta(numero, 30),
        "paginas": _corta(paginas, 30), "edicao": _corta(edicao, 30),
        "paginas_total": paginas_total,
    }


def _veiculo(nome: str, categoria: str) -> dict | None:
    nome = _corta(nome, 300)
    return {"nome": nome, "categoria": categoria} if nome else None


# --- BibTeX ------------------------------------------------------------------

_ACENTOS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", '"': "\u0308",
            "c": "\u0327", "=": "\u0304", ".": "\u0307", "u": "\u0306", "v": "\u030c",
            "H": "\u030b", "k": "\u0328"}
_SIMBOLOS = {r"\ss": "ß", r"\o": "ø", r"\O": "Ø", r"\ae": "æ", r"\AE": "Æ", r"\aa": "å",
             r"\AA": "Å", r"\l": "ł", r"\L": "Ł", r"\i": "ı", r"\&": "&", r"\%": "%",
             r"\$": "$", r"\_": "_", r"\#": "#", "---": "—", "--": "–", "~": " "}


def _latex(texto: str) -> str:
    """Acentos e símbolos comuns do LaTeX em Unicode; o resto das chaves sai."""
    def acento(m):
        letra = m.group(2) or m.group(3)
        letra = {"\\i": "i", "\\j": "j"}.get(letra, letra)
        return unicodedata.normalize("NFC", letra + _ACENTOS[m.group(1)])

    t = re.sub(r"\\(['`^~\"=.])\s*(?:\{\s*(\\?[A-Za-z])\s*\}|(\\?[A-Za-z]))", acento, texto)
    t = re.sub(r"\\([cuvHk])(?:\s*\{\s*(\\?[A-Za-z])\s*\}|\s+(\\?[A-Za-z]))", acento, t)
    for de, para in sorted(_SIMBOLOS.items(), key=lambda kv: -len(kv[0])):
        t = t.replace(de, para)
    t = re.sub(r"\\(emph|textit|textbf|textsc|mathrm|text)\s*", "", t)
    t = t.replace("{", "").replace("}", "")
    return " ".join(t.split())


# Padrões do leitor de BibTeX, aplicados a partir de uma posição (`padrao.match(texto, i)`):
# fatiar o texto (`texto[i:]`) copiava o resto do arquivo a cada campo, e um arquivo de 5 MB
# levava minutos (avaliação de segurança de 25/12/2026).
_BIB_PALAVRA = re.compile(r"[^\s,#})]+")
_BIB_CHAVE = re.compile(r"\s*([^,\s]*)\s*,")
_BIB_CAMPO = re.compile(r"\s*([A-Za-z][\w\-:.+]*)\s*=")
_BIB_VIRGULA = re.compile(r"\s*,")


def _bib_valor(texto: str, i: int, macros: dict) -> tuple[str, int]:
    """Lê um valor a partir de i: {…}, "…", número ou macro, juntados por #."""
    partes = []
    n = len(texto)
    while True:
        while i < n and texto[i].isspace():
            i += 1
        if i >= n:
            break
        c = texto[i]
        if c == "{":
            nivel, j = 0, i
            while j < n:
                if texto[j] == "\\":
                    j += 2
                    continue
                if texto[j] == "{":
                    nivel += 1
                elif texto[j] == "}":
                    nivel -= 1
                    if nivel == 0:
                        break
                j += 1
            partes.append(texto[i + 1:j])
            i = j + 1
        elif c == '"':
            nivel, j = 0, i + 1
            while j < n:
                if texto[j] == "\\":
                    j += 2
                    continue
                if texto[j] == "{":
                    nivel += 1
                elif texto[j] == "}":
                    nivel -= 1
                elif texto[j] == '"' and nivel == 0:
                    break
                j += 1
            partes.append(texto[i + 1:j])
            i = j + 1
        else:
            m = _BIB_PALAVRA.match(texto, i)
            palavra = m.group(0) if m else ""
            partes.append(macros.get(palavra.lower(), palavra))
            i += len(palavra) or 1
        while i < n and texto[i].isspace():
            i += 1
        if i < n and texto[i] == "#":
            i += 1
            continue
        break
    return "".join(partes), i


def _bib_entradas(texto: str):
    macros = {m: m.capitalize() for m in ("jan", "feb", "mar", "apr", "may", "jun", "jul",
                                           "aug", "sep", "oct", "nov", "dec")}
    lido = 0  # até onde a entrada anterior foi lida
    for m in re.finditer(r"@\s*([A-Za-z]+)\s*([{(])", texto):
        # Um "@" dentro de um valor já lido não é entrada nova. Sem isso, um valor com a chave
        # aberta, que vai até o fim do arquivo, era relido a cada "@" seguinte.
        if m.start() < lido:
            continue
        tipo = m.group(1).lower()
        i = m.end()
        if tipo in ("comment", "preamble"):
            continue
        campos = {}
        n = len(texto)
        if tipo != "string":
            fim_chave = _BIB_CHAVE.match(texto, i)
            if not fim_chave:
                continue
            i = fim_chave.end()
        while i < n:
            campo = _BIB_CAMPO.match(texto, i)
            if not campo:
                break
            i = campo.end()
            valor, i = _bib_valor(texto, i, macros)
            campos[campo.group(1).lower()] = valor
            sep = _BIB_VIRGULA.match(texto, i)
            if not sep:
                break
            i = sep.end()
        lido = i
        if tipo == "string":
            macros.update({k: v for k, v in campos.items()})
            continue
        yield tipo, campos


_TIPOS_BIB = {
    "article": TipoItem.ARTIGO, "book": TipoItem.LIVRO, "mvbook": TipoItem.LIVRO,
    "booklet": TipoItem.LIVRO, "inbook": TipoItem.CAPITULO, "incollection": TipoItem.CAPITULO,
    "inproceedings": TipoItem.CAPITULO, "conference": TipoItem.CAPITULO,
    "phdthesis": TipoItem.TESE, "mastersthesis": TipoItem.TESE, "thesis": TipoItem.TESE,
    "software": TipoItem.REPOSITORIO, "manual": TipoItem.DOCUMENTACAO,
    "video": TipoItem.VIDEO, "movie": TipoItem.VIDEO,
}


def de_bibtex(texto: str) -> dict:
    p = _Pacote()
    sem_titulo = 0
    for tipo_bib, c in _bib_entradas(texto):
        campos = {k: _latex(v) for k, v in c.items()}
        titulo = campos.get("title", "")
        if not titulo:
            sem_titulo += 1
            _limite_de_entradas(sem_titulo + len(p.itens))
            continue
        tipo = _TIPOS_BIB.get(tipo_bib, TipoItem.OUTRO)
        grau = ""
        if tipo_bib == "phdthesis":
            grau = "doutorado"
        elif tipo_bib == "mastersthesis":
            grau = "mestrado"
        elif tipo_bib == "thesis":
            t = campos.get("type", "").lower()
            grau = "doutorado" if "phd" in t or "dout" in t else (
                "mestrado" if "master" in t or "mestr" in t else "")
        if tipo == TipoItem.OUTRO and "proceedings" in campos.get("booktitle", "").lower():
            tipo = TipoItem.CAPITULO
        autores = _autores(re.split(r"\s+and\s+", c.get("author", ""), flags=re.I)) \
            if c.get("author") else []
        autores = [{k: _latex(v) for k, v in a.items()} for a in autores]
        if tipo == TipoItem.ARTIGO:
            onde = _veiculo(campos.get("journal") or campos.get("journaltitle", ""), "periodico")
        elif tipo == TipoItem.TESE:
            onde = _veiculo(campos.get("school") or campos.get("institution", ""), "instituicao")
        elif tipo == TipoItem.CAPITULO and tipo_bib in ("inproceedings", "conference"):
            onde = _veiculo(campos.get("eventtitle", "") or campos.get("booktitle", ""), "evento")
        else:
            onde = None
        editora = _veiculo(campos.get("publisher", ""), "editora")
        palavras = re.split(r"[;,]", campos.get("keywords", "")) + \
            re.split(r"[;,]", campos.get("mendeley-tags", ""))
        notas = "\n\n".join(x for x in (campos.get("note", ""), campos.get("annote", ""),
                                        campos.get("annotation", "")) if x)
        p.adicionar(
            _item(tipo, titulo, autores=autores,
                  ano=_ano(campos.get("year", "") or campos.get("date", "")),
                  doi=campos.get("doi", ""), isbn=campos.get("isbn", ""),
                  url=c.get("url", "").strip(), onde=onde, editora=editora,
                  titulo_obra=campos.get("booktitle", "") if tipo == TipoItem.CAPITULO else "",
                  volume=campos.get("volume", ""), numero=campos.get("number", ""),
                  paginas=campos.get("pages", "").replace("–", "-"),
                  edicao=campos.get("edition", ""), grau=grau),
            {"status": Status.QUERO_ESTUDAR, "topicos": _topicos(palavras),
             "notas": notas[:100_000]})
    if sem_titulo:
        p.avisos.append(_contagem(sem_titulo, "entrada sem título ficou",
                                  "entradas sem título ficaram") + " de fora.")
    return p.pacote("bibtex")


# --- RIS ---------------------------------------------------------------------

_TIPOS_RIS = {
    "JOUR": TipoItem.ARTIGO, "JFULL": TipoItem.ARTIGO, "MGZN": TipoItem.ARTIGO,
    "NEWS": TipoItem.ARTIGO, "EJOUR": TipoItem.ARTIGO,
    "BOOK": TipoItem.LIVRO, "EBOOK": TipoItem.LIVRO, "EDBOOK": TipoItem.LIVRO,
    "CHAP": TipoItem.CAPITULO, "ECHAP": TipoItem.CAPITULO, "CONF": TipoItem.CAPITULO,
    "CPAPER": TipoItem.CAPITULO, "THES": TipoItem.TESE, "COMP": TipoItem.REPOSITORIO,
    "VIDEO": TipoItem.VIDEO, "MPCT": TipoItem.VIDEO, "SOUND": TipoItem.PODCAST,
}


def _ris_registros(texto: str):
    # Cada valor é uma lista de pedaços, juntados só no fim: somar texto a uma string que só
    # cresce (uma linha continuada por vez) levava minutos num arquivo de 5 MB.
    atual: dict[str, list[list[str]]] | None = None
    ultima = None

    def pronto(r):
        return {tag: [" ".join(pedacos) for pedacos in valores] for tag, valores in r.items()}

    for linha in texto.splitlines():
        m = re.match(r"^([A-Z][A-Z0-9])  -\s?(.*)$", linha)
        if not m:
            if atual is not None and ultima and linha.strip():
                atual[ultima][-1].append(linha.strip())  # linha continuada
            continue
        tag, valor = m.group(1), m.group(2).strip()
        if tag == "TY":
            atual = {"TY": [[valor]]}
            ultima = "TY"
        elif tag == "ER":
            if atual is not None:
                yield pronto(atual)
            atual, ultima = None, None
        elif atual is not None:
            atual.setdefault(tag, []).append([valor])
            ultima = tag
    if atual is not None:
        yield pronto(atual)


def de_ris(texto: str) -> dict:
    p = _Pacote()
    sem_titulo = 0
    for r in _ris_registros(texto):
        def um(*tags, r=r):
            for t in tags:
                if r.get(t) and r[t][0]:
                    return r[t][0]
            return ""

        titulo = um("TI", "T1", "CT", "BT")
        if not titulo:
            sem_titulo += 1
            _limite_de_entradas(sem_titulo + len(p.itens))
            continue
        tipo_ris = um("TY").upper()
        tipo = _TIPOS_RIS.get(tipo_ris, TipoItem.OUTRO)
        nomes = (r.get("AU") or []) + (r.get("A1") or [])
        sn = um("SN")
        isbn = normalizar_isbn(sn) if sn and tipo != TipoItem.ARTIGO else None
        doi = um("DO") or (um("UR") if "doi.org/" in um("UR") else "")
        sp, ep = um("SP"), um("EP")
        if tipo == TipoItem.ARTIGO:
            onde = _veiculo(um("JO", "JF", "T2", "JA", "J2"), "periodico")
            titulo_obra = ""
        elif tipo == TipoItem.TESE:
            onde, titulo_obra = _veiculo(um("PB"), "instituicao"), ""
        elif tipo == TipoItem.CAPITULO:
            onde = _veiculo(um("T2"), "evento") if tipo_ris in ("CONF", "CPAPER") else None
            titulo_obra = um("T2", "BT")
        else:
            onde, titulo_obra = None, ""
        grau = ""
        if tipo == TipoItem.TESE:
            m3 = um("M3").lower()
            grau = "doutorado" if "phd" in m3 or "dout" in m3 else (
                "mestrado" if "master" in m3 or "mestr" in m3 else "")
        notas = "\n\n".join(_html_para_texto(n) for n in (r.get("N1") or []) if n)
        p.adicionar(
            _item(tipo, titulo, autores=_autores(nomes), ano=_ano(um("PY", "Y1", "DA")),
                  doi=doi, isbn=isbn or "", url=um("UR"), onde=onde,
                  editora=_veiculo(um("PB"), "editora") if tipo != TipoItem.TESE else None,
                  titulo_obra=titulo_obra, volume=um("VL"), numero=um("IS"),
                  paginas=f"{sp}-{ep}" if sp and ep else sp, edicao=um("ET"), grau=grau),
            {"status": Status.QUERO_ESTUDAR, "topicos": _topicos(r.get("KW") or []),
             "notas": notas[:100_000]})
    if sem_titulo:
        p.avisos.append(_contagem(sem_titulo, "registro sem título ficou",
                                  "registros sem título ficaram") + " de fora.")
    return p.pacote("ris")


# --- Goodreads e StoryGraph ---------------------------------------------------

_ABANDONADO = ("did-not-finish", "dnf", "abandoned", "abandonados", "abandonado")


def _linhas_csv(texto: str) -> list[dict]:
    leitor = csv.DictReader(io.StringIO(texto))
    linhas = []
    try:
        for linha in leitor:
            linhas.append({(k or "").strip(): (v or "").strip() for k, v in linha.items()
                           if isinstance(v, str)})
            if len(linhas) > LIMITE_ITENS:
                raise ArquivoInvalido(f"o arquivo passa de {LIMITE_ITENS} obras")
    except csv.Error as e:
        raise ArquivoInvalido(f"não consegui ler o CSV ({e})") from None
    return linhas


def _isbn_goodreads(texto: str) -> str:
    return re.sub(r'[="\s]', "", texto or "")


def _estrelas(texto: str) -> int | None:
    try:
        n = float((texto or "").replace(",", "."))
    except ValueError:
        return None
    n = int(n + 0.5)
    return n if 1 <= n <= 5 else None


def _status_estante(estante: str) -> tuple[str, bool]:
    e = estante.strip().lower()
    if e == "read":
        return Status.CONCLUIDO, False
    if e == "currently-reading":
        return Status.ESTUDANDO, False
    if e == "paused":
        return Status.PAUSADO, False
    if e in _ABANDONADO:
        return Status.PAUSADO, True
    return Status.QUERO_ESTUDAR, False


def _registro_leitura(status, arquivado, *, avaliacao, notas, topicos, total,
                      adicionado, iniciado=None, concluido=None) -> dict:
    momento = f"{adicionado}T12:00:00" if adicionado else None
    return {
        "status": status, "arquivado": arquivado or None, "avaliacao": avaliacao,
        "notas": notas[:100_000], "topicos": _topicos(topicos), "total": total,
        # Lido inteiro: a barra de progresso fica cheia, não "0 de 256 páginas".
        "posicao": total if total and status == Status.CONCLUIDO else None,
        "iniciado_em": iniciado if status != Status.QUERO_ESTUDAR else None,
        "concluido_em": concluido if status == Status.CONCLUIDO else None,
        "criado_em": momento,
        "atualizado_em": f"{concluido}T12:00:00" if concluido and status == Status.CONCLUIDO
        else momento,
    }


def de_goodreads(texto: str) -> dict:
    p = _Pacote()
    for linha in _linhas_csv(texto):
        titulo = linha.get("Title", "")
        if not titulo:
            continue
        autores = [linha.get("Author l-f") or linha.get("Author", "")]
        autores += [a for a in linha.get("Additional Authors", "").split(",")]
        estante = linha.get("Exclusive Shelf", "")
        status, arquivado = _status_estante(estante)
        outras = [s for s in linha.get("Bookshelves", "").split(",")
                  if s.strip() and s.strip().lower() not in
                  ("read", "currently-reading", "to-read", estante.lower())]
        revisao = _html_para_texto(linha.get("My Review", ""))
        privadas = linha.get("Private Notes", "")
        notas = "\n\n".join(x for x in (revisao, privadas) if x)
        paginas = _paginas(linha.get("Number of Pages", ""))
        p.adicionar(
            _item(TipoItem.LIVRO, titulo, autores=_autores(autores),
                  ano=_ano(linha.get("Original Publication Year", "")
                           or linha.get("Year Published", "")),
                  isbn=_isbn_goodreads(linha.get("ISBN13", "")) or
                  _isbn_goodreads(linha.get("ISBN", "")),
                  editora=_veiculo(linha.get("Publisher", ""), "editora"),
                  paginas_total=paginas),
            _registro_leitura(status, arquivado, avaliacao=_estrelas(linha.get("My Rating")),
                              notas=notas, topicos=outras, total=paginas,
                              adicionado=_data_barra(linha.get("Date Added", "")),
                              concluido=_data_barra(linha.get("Date Read", ""))))
    return p.pacote("goodreads")


def de_storygraph(texto: str) -> dict:
    p = _Pacote()
    for linha in _linhas_csv(texto):
        titulo = linha.get("Title", "")
        if not titulo:
            continue
        status, arquivado = _status_estante(linha.get("Read Status", ""))
        # "Dates Read": "2023/01/01-2023/05/14, 2024/02/01-…"; vale a última leitura.
        ultima = (linha.get("Dates Read", "").split(",") or [""])[-1]
        datas = re.findall(r"\d{4}/\d{1,2}/\d{1,2}", ultima)
        iniciado = _data_barra(datas[0]) if len(datas) > 1 else None
        concluido = _data_barra(linha.get("Last Date Read", "")) or (
            _data_barra(datas[-1]) if datas else None)
        p.adicionar(
            _item(TipoItem.LIVRO, titulo, autores=_autores(linha.get("Authors", "").split(",")),
                  isbn=_isbn_goodreads(linha.get("ISBN/UID", ""))),
            _registro_leitura(status, arquivado, avaliacao=_estrelas(linha.get("Star Rating")),
                              notas=_html_para_texto(linha.get("Review", "")),
                              topicos=linha.get("Tags", "").split(","), total=None,
                              adicionado=_data_barra(linha.get("Date Added", "")),
                              iniciado=iniciado, concluido=concluido))
    return p.pacote("storygraph")


# --- Anki --------------------------------------------------------------------

_SEPARADORES = {"tab": "\t", "comma": ",", "semicolon": ";", "pipe": "|", "space": " ",
                "colon": ":"}


_INICIO_CLOZE = re.compile(r"\{\{c\d+::")


def _cloze(texto: str) -> tuple[str, str]:
    """'{{c1::Brasília::capital}} é…' → ('[capital] é…', 'Brasília é…').

    Lido com find, sem expressão regular para o miolo: a expressão antiga, com dois grupos
    preguiçosos, levava minutos numa linha com uma lacuna aberta e sem "}}" (avaliação de
    segurança de 25/12/2026). Uma lacuna sem "}}" fica como está."""
    frente, resposta, i = [], [], 0
    while (m := _INICIO_CLOZE.search(texto, i)) is not None:
        fim = texto.find("}}", m.end())
        if fim < 0:
            break
        miolo = texto[m.end():fim]
        palavra, _, dica = miolo.partition("::")
        frente += [texto[i:m.start()], f"[{dica or '…'}]"]
        resposta += [texto[i:m.start()], palavra]
        i = fim + 2
    frente.append(texto[i:])
    resposta.append(texto[i:])
    return "".join(frente), "".join(resposta)


def de_anki(texto: str) -> dict:
    p = _Pacote()
    separador = "\t"
    colunas = {}
    linhas = []
    for linha in texto.splitlines():
        if linha.startswith("#"):
            m = re.match(r"#\s*([\w ]+?)\s*:\s*(.*)$", linha)
            if m:
                chave, valor = m.group(1).lower(), m.group(2).strip()
                if chave == "separator":
                    separador = _SEPARADORES.get(valor.lower(), valor[:1] or "\t")
                elif chave.endswith(" column") and valor.isdigit():
                    colunas[chave[:-7]] = int(valor) - 1
            continue
        if linha.strip():
            linhas.append(linha)
    if "tags" not in colunas and linhas and "\t" in separador:
        # Exportações antigas e a do próprio Cotidia: frente, resposta e etiquetas.
        if all(len(x.split(separador)) == 3 for x in linhas[:20]):
            colunas["tags"] = 2
    vistas, repetidas, sem_frente = set(), 0, 0
    try:
        linhas_lidas = list(csv.reader(linhas, delimiter=separador))
    except csv.Error as e:
        raise ArquivoInvalido(f"não consegui ler o arquivo do Anki ({e})") from None
    for campos in linhas_lidas:
        if len(p.cartoes) >= LIMITE_ITENS:
            raise ArquivoInvalido(f"o arquivo passa de {LIMITE_ITENS} cartões")
        reservadas = set(colunas.values())
        conteudo = [_html_para_texto(c) for i, c in enumerate(campos) if i not in reservadas]
        if not conteudo or not conteudo[0]:
            sem_frente += 1
            continue
        frente, resposta = conteudo[0], conteudo[1] if len(conteudo) > 1 else ""
        if "{{c" in frente:
            frente, completo = _cloze(frente)
            resposta = "\n\n".join(x for x in (completo, resposta) if x)
        exemplo = "\n\n".join(c for c in conteudo[2:] if c)
        etiquetas = []
        if "tags" in colunas and colunas["tags"] < len(campos):
            etiquetas = campos[colunas["tags"]].split()
        if "deck" in colunas and colunas["deck"] < len(campos):
            etiquetas.append(campos[colunas["deck"]].split("::")[-1])
        if len(frente) > 500:
            resposta = f"{frente}\n\n{resposta}".strip()
            frente = frente[:497].rstrip() + "…"
        chave = " ".join(frente.lower().split())
        if chave in vistas:
            repetidas += 1
            continue
        vistas.add(chave)
        p.cartoes.append({"frente": frente, "verso": resposta[:5000], "exemplo": exemplo[:5000],
                          "topicos": _topicos(etiquetas)})
    if sem_frente:
        p.avisos.append(_contagem(sem_frente, "linha sem frente ficou",
                                  "linhas sem frente ficaram") + " de fora.")
    if repetidas:
        p.avisos.append(_contagem(repetidas, "cartão com a frente repetida entra",
                                  "cartões com a frente repetida entram") + " uma vez só.")
    return p.pacote("anki")
