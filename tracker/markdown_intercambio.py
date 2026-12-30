"""Intercâmbio Markdown sem extrair arquivos nem consultar a rede."""

import hashlib
import io
import json
import re
import stat
import zipfile
from pathlib import PurePosixPath

from .portabilidade import FORMATO, TAMANHO_MAXIMO, VERSAO, ArquivoInvalido

MAX_TEXTO = 50_000
MAX_BYTES = MAX_TEXTO * 4
MAX_ENTRADAS = 2000
MAX_NOTAS = 500
_EXTENSOES = {".md", ".markdown", ".txt"}


def _hash(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _partes(caminho):
    if (not caminho or "\\" in caminho or "\0" in caminho or caminho.startswith("/")
            or re.match(r"^[a-zA-Z]:", caminho)):
        raise ArquivoInvalido("Caminho inválido no ZIP.")
    partes = caminho.split("/")
    if any(p in ("", ".", "..") for p in partes):
        raise ArquivoInvalido("Caminho inválido no ZIP.")
    return partes


def _nome_notion(nome):
    return re.sub(r"\s+(?:[a-f0-9]{32}|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})$",
                  "", nome, flags=re.IGNORECASE).strip()


def _limitar(nome):
    return nome if len(nome) <= 200 else f"{nome[:189].rstrip()} · {_hash(nome)[:8]}"


def _arquivos_zip(conteudo):
    textos, pastas, vistos = {}, set(), set()
    outros = grandes = 0
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
            entradas = z.infolist()
            if len(entradas) > MAX_ENTRADAS:
                raise ArquivoInvalido("O ZIP tem arquivos demais.")
            # Limite também para arquivos ignorados: não aceite um ZIP-bomba.
            if sum(i.file_size for i in entradas) > TAMANHO_MAXIMO:
                raise ArquivoInvalido("O ZIP descompactado passa de 5 MB.")
            for i in entradas:
                if "\0" in i.orig_filename:
                    raise ArquivoInvalido("Caminho inválido no ZIP.")
                caminho = i.filename.rstrip("/") if i.is_dir() else i.filename
                partes = _partes(caminho)
                if caminho in vistos:
                    raise ArquivoInvalido("O ZIP contém caminhos repetidos.")
                vistos.add(caminho)
                if stat.S_ISLNK(i.external_attr >> 16):
                    raise ArquivoInvalido("O ZIP contém um link simbólico.")
                if i.flag_bits & 1:
                    raise ArquivoInvalido("O ZIP contém arquivo criptografado.")
                if any(p.startswith(".") or p == "__MACOSX" for p in partes):
                    continue
                for n in range(1, len(partes)):
                    pastas.add("/".join(partes[:n]))
                if i.is_dir():
                    pastas.add(caminho)
                    continue
                if PurePosixPath(caminho).suffix.lower() not in _EXTENSOES:
                    outros += 1
                    continue
                if i.file_size > MAX_BYTES:
                    grandes += 1
                    continue
                with z.open(i) as arquivo:
                    bytes_texto = arquivo.read(MAX_BYTES + 1)
                if len(bytes_texto) != i.file_size or len(bytes_texto) > MAX_BYTES:
                    raise ArquivoInvalido("Arquivo incompleto ou grande demais no ZIP.")
                textos[caminho] = bytes_texto
    except (zipfile.BadZipFile, RuntimeError, OSError, NotImplementedError):
        raise ArquivoInvalido("Não foi possível ler o ZIP de Markdown.") from None
    return textos, pastas, outros, grandes


def importar(conteudo: bytes, nome: str, organizar=True) -> dict:
    if len(conteudo) > TAMANHO_MAXIMO:
        raise ArquivoInvalido("O arquivo passa de 5 MB.")
    zipado = nome.lower().endswith(".zip")
    if zipado:
        textos, pastas, outros, grandes = _arquivos_zip(conteudo)
    else:
        _partes(nome)
        if PurePosixPath(nome).suffix.lower() not in _EXTENSOES:
            raise ArquivoInvalido("Escolha Markdown, texto ou ZIP.")
        if len(conteudo) > MAX_BYTES:
            raise ArquivoInvalido("A anotação passa de 50.000 caracteres.")
        textos, pastas, outros, grandes = {nome: conteudo}, set(), 0, 0

    notas, colecoes, invalidos = [], {}, 0
    for caminho, dados in textos.items():
        try:
            texto = dados.decode("utf-8-sig")
        except UnicodeDecodeError:
            invalidos += 1
            continue
        if len(texto) > MAX_TEXTO:
            grandes += 1
            continue
        if not texto.strip() or "\0" in texto:
            invalidos += 1
            continue
        partes = _partes(caminho)
        base = PurePosixPath(partes[-1]).stem
        pai = partes[:-1]
        if "/".join([*pai, base]) in pastas:
            pai.append(base)
        nome_colecao = " / ".join(filter(None, map(_nome_notion, pai)))
        colecao = None
        if organizar and nome_colecao:
            candidata = _limitar(nome_colecao)
            colecao = colecoes.setdefault(candidata.casefold(), {
                "nome": candidata, "descricao": "Importada de Markdown",
                "secoes": [], "entradas": [],
            })["nome"]
        heading = re.match(r"^#\s+([^\r\n]+)", texto.lstrip())
        titulo = (heading.group(1).strip() if heading else "") or _nome_notion(base)
        # O JSON compacto e UTF-8 reproduz a identidade por caminho/conteúdo do Flutter.
        chave = _hash(json.dumps([caminho, texto], ensure_ascii=False, separators=(",", ":")))
        notas.append({"_id_local": "md:" + chave, "titulo": _limitar(titulo),
                      "texto": texto, "colecao": colecao, "topicos": [], "fixada": False})
        if len(notas) > MAX_NOTAS:
            raise ArquivoInvalido("Importe até 500 anotações por vez.")
    if not notas:
        raise ArquivoInvalido("Nenhuma anotação válida. Use Markdown UTF-8 ou ZIP sem ZIP interno.")
    avisos = []
    if outros:
        avisos.append(f"{outros} anexos ou arquivos de outros formatos não serão importados.")
    if grandes:
        avisos.append(f"{grandes} anotações acima do limite não serão importadas.")
    if invalidos:
        avisos.append(f"{invalidos} anotações vazias ou inválidas não serão importadas.")
    avisos.append("Mesmo caminho e conteúdo não duplicam; uma edição vira outra anotação.")
    if zipado:
        avisos.append("Links e referências a anexos permanecem como texto; nada será baixado.")
    pacote = {"formato": FORMATO, "versao": VERSAO, "_cotidia_offline": 1,
              "colecoes": list(colecoes.values()), "_anotacoes": notas, "avisos": avisos}
    if len(json.dumps(pacote, ensure_ascii=False).encode("utf-8")) > TAMANHO_MAXIMO:
        raise ArquivoInvalido("O conteúdo convertido passa de 5 MB.")
    return pacote
