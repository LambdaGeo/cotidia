"""ZIP portátil Cotidia v1 (mesmo envelope do Android). Nunca extrai caminhos no disco."""

import hashlib
import io
import json
import re
import zipfile

from django.db import transaction
from PIL import Image, ImageOps

from . import portabilidade
from .models import Registro
from .portabilidade import ArquivoInvalido

# Limite menor que o Android, compatível com o upload padrão do servidor e a sessão de prévia.
LIMITE_ZIP = 8 * 1024 * 1024
LIMITE_IMAGEM = 8 * 1024 * 1024
NOME_CAPA = re.compile(r"capas/[1-9][0-9]*\.png")
DADOS = "cotidia.json"
MANIFESTO = "manifesto.json"


def _hash(dados):
    return hashlib.sha256(dados).hexdigest()


def _json(dados):
    return json.dumps(dados, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _imagem(dados, formato):
    """Redimensiona sem cortar, remove metadados e valida a imagem efetivamente."""
    if not dados or len(dados) > LIMITE_IMAGEM:
        raise ArquivoInvalido("capa grande demais ou vazia")
    try:
        with Image.open(io.BytesIO(dados)) as img:
            if img.width * img.height > 40_000_000:
                raise ArquivoInvalido("capa com dimensões excessivas")
            img = ImageOps.exif_transpose(img).convert("RGBA")
            img.thumbnail((480, 640))
            buffer = io.BytesIO()
            img.save(buffer, formato)
            return buffer.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ArquivoInvalido("capa inválida no backup") from exc


def exportar(usuario, colecao_ids=None):
    mapa = {}
    dados = portabilidade.exportar(usuario, colecao_ids, mapa=mapa)
    dados["_cotidia_offline"] = 1
    texto = _json(dados)
    portabilidade.ler(texto)
    manifesto = {
        "formato": "cotidia-backup", "versao": 1, "dados_sha256": _hash(texto),
        "aparencia": "system", "capas": [],
    }
    total = len(texto)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as arquivo:
        arquivo.writestr(DADOS, texto)
        for ref, r in mapa.items():
            if r.capa_pessoal:
                imagem = _imagem(bytes(r.capa_pessoal), "PNG")
            elif r.item.capa:
                try:
                    with r.item.capa.open("rb") as capa:
                        imagem = _imagem(capa.read(LIMITE_IMAGEM + 1), "PNG")
                except OSError as exc:
                    raise ArquivoInvalido("não foi possível ler uma capa do catálogo") from exc
            else:
                continue
            total += len(imagem)
            if total > LIMITE_ZIP:
                raise ArquivoInvalido("backup excede 8 MB; exporte coleções separadamente")
            nome = f"capas/{len(manifesto['capas']) + 1}.png"
            arquivo.writestr(nome, imagem)
            manifesto["capas"].append({"item": ref, "arquivo": nome, "sha256": _hash(imagem)})
        descricao = _json(manifesto)
        if total + len(descricao) > LIMITE_ZIP:
            raise ArquivoInvalido("backup excede 8 MB; exporte coleções separadamente")
        arquivo.writestr(MANIFESTO, descricao)
    if buffer.tell() > LIMITE_ZIP:
        raise ArquivoInvalido("backup excede 8 MB")
    return buffer.getvalue()


def ler(conteudo):
    """Confere nomes, tamanhos, hashes, referências e imagens antes de qualquer gravação."""
    if len(conteudo) > LIMITE_ZIP:
        raise ArquivoInvalido("backup excede 8 MB")
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as arquivo:
            infos = arquivo.infolist()
            nomes = {i.filename for i in infos}
            if (len(infos) > 20_002 or len(nomes) != len(infos)
                    or sum(i.file_size for i in infos) > LIMITE_ZIP
                    or any(i.is_dir() or i.flag_bits & 1 or (
                        i.filename not in (DADOS, MANIFESTO)
                        and not NOME_CAPA.fullmatch(i.filename)) for i in infos)):
                raise ArquivoInvalido("estrutura ou tamanho do ZIP inválido")
            manifesto = json.loads(arquivo.read(MANIFESTO))
            if (not isinstance(manifesto, dict) or manifesto.get("formato") != "cotidia-backup"
                    or manifesto.get("versao") != 1
                    or manifesto.get("aparencia") not in ("light", "dark", "system")
                    or not isinstance(manifesto.get("capas"), list)):
                raise ArquivoInvalido("manifesto de backup inválido")
            texto = arquivo.read(DADOS)
            if _hash(texto) != manifesto.get("dados_sha256"):
                raise ArquivoInvalido("dados do backup corrompidos")
            dados = portabilidade.ler(texto)
            if dados.get("_cotidia_offline") != 1:
                raise ArquivoInvalido("backup sem dados nativos")
            refs = {r["item"] for r in portabilidade._lista(dados, "registros", "backup")
                    if isinstance(r, dict) and isinstance(r.get("item"), str)}
            nomes -= {DADOS, MANIFESTO}
            capas = {}
            for c in manifesto["capas"]:
                if not isinstance(c, dict):
                    raise ArquivoInvalido("vínculo de capa inválido")
                ref, nome = c.get("item"), c.get("arquivo")
                if (not isinstance(ref, str) or ref not in refs or ref in capas
                        or not isinstance(nome, str) or nome not in nomes):
                    raise ArquivoInvalido("vínculo de capa inválido")
                imagem = arquivo.read(nome)
                if _hash(imagem) != c.get("sha256"):
                    raise ArquivoInvalido("capa corrompida")
                capas[ref] = _imagem(imagem, "WEBP")
                nomes.remove(nome)
            if nomes:
                raise ArquivoInvalido("arquivos não declarados no manifesto")
            return dados, capas
    except (zipfile.BadZipFile, KeyError, ValueError, OSError, RuntimeError,
            NotImplementedError) as exc:
        raise ArquivoInvalido("não foi possível ler o ZIP do Cotidia") from exc


def importar(usuario, conteudo, *, confirmar=True, manter_visibilidade=False):
    dados, capas = ler(conteudo)
    with transaction.atomic():
        resumo = portabilidade.importar(usuario, dados, manter_visibilidade=manter_visibilidade)
        for ref, imagem in capas.items():
            pk = resumo.mapa_registros.get(ref)
            if pk is None:
                raise ArquivoInvalido("capa sem registro correspondente")
            n = Registro.objects.filter(usuario=usuario, pk=pk, capa_pessoal__isnull=True).update(
                capa_pessoal=imagem)
            resumo.capas_novas += n
            resumo.capas_preservadas += 1 - n
        if not confirmar:
            transaction.set_rollback(True)
    return resumo
