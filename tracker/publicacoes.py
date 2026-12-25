"""Minhas publicações (ADR 0090): obras que a pessoa escreveu, sem status nem tempo de estudo.

A pessoa se liga a um autor do catálogo ("Sou eu"). Suas publicações são os itens com
autoria desse autor, cadastrados por ela ("Eu escrevi" no "+ Novo") ou por qualquer outra
pessoa. Nada disso cria registro: a Biblioteca, as metas e a constância não mudam.
"""

from django.db import transaction
from django.db.models import F

from . import catalogo
from .models import Autor, Autoria, Indicacao, Item, Perfil
from .normalizacao import chave_texto, separar_nome
from .servicos import Invalido, NaoEncontrado, perfil_de, pode_editar_item

# Valor que o "+ Novo" envia no lugar do status quando a obra é sua.
ESCREVI = "escrevi"

SEM_PERMISSAO = ("Esta obra foi cadastrada por outra pessoa, então não dá para mudar os "
                 "autores daqui. Escolha seu nome na lista, ou peça a quem cadastrou para "
                 "corrigir.")


def meu_autor(usuario) -> Autor | None:
    if not getattr(usuario, "is_authenticated", False):
        return None
    return Autor.objects.filter(perfil__usuario=usuario).first()


def dono_do_autor(autor: Autor):
    """A pessoa ligada ao autor, ou None."""
    p = Perfil.objects.filter(autor=autor).select_related("usuario").first()
    return p.usuario if p else None


def publicacoes(usuario, leitor=None) -> list[Item]:
    """As obras da pessoa, da mais recente para a mais antiga pelo ano. Só as que `leitor`
    pode ver (a mesma regra do catálogo): uma obra privada de outra pessoa com o mesmo autor
    não entra, nem para a própria pessoa (avaliação de segurança de 25/12/2026)."""
    autor = meu_autor(usuario)
    if autor is None:
        return []
    visiveis = catalogo.itens_visiveis(Item.objects.filter(autorias__autor=autor), leitor)
    return list(
        Item.objects.filter(id__in=visiveis.values("id"))
        .select_related("onde").prefetch_related("autorias__autor")
        .order_by(F("ano").desc(nulls_last=True), "titulo"))


@transaction.atomic
def sou_eu(usuario, autor_id: int, conferir: bool = True) -> Autor:
    """Liga a pessoa ao autor. Troca a ligação anterior, se havia. `conferir=False` só para
    o autor que o próprio app acabou de criar com o nome da pessoa ("Eu escrevi")."""
    try:
        autor = Autor.objects.get(id=autor_id)
    except Autor.DoesNotExist:
        raise NaoEncontrado("autor não encontrado") from None
    # Só o autor de uma obra que a pessoa pode ver (avaliação de segurança de 25/12/2026):
    # antes, qualquer número de autor servia, inclusive o de uma obra privada de outra pessoa.
    if conferir and not autor_visivel(usuario, autor):
        raise NaoEncontrado("autor não encontrado")
    p = perfil_de(usuario)
    if p.autor_id == autor.id:
        return autor
    if Perfil.objects.filter(autor=autor).exclude(usuario=usuario).exists():
        raise Invalido("Este autor já está ligado a outra pessoa.")
    p.autor = autor
    p.save(update_fields=["autor"])
    return autor


def autor_visivel(leitor, autor: Autor) -> bool:
    """O autor tem alguma obra que `leitor` pode ver, ou está ligado ao próprio leitor."""
    if getattr(leitor, "is_authenticated", False) and Perfil.objects.filter(
            usuario=leitor, autor=autor).exists():
        return True
    leitor = leitor if getattr(leitor, "is_authenticated", False) else None
    qs = Item.objects.filter(autorias__autor=autor)
    if not qs.exists():
        return True  # autor ainda sem obra: não há o que esconder
    if leitor is not None and (
            qs.filter(criado_por=leitor).exists()
            or Indicacao.objects.filter(para=leitor, item__autorias__autor=autor).exists()):
        return True
    return catalogo.itens_visiveis(qs, leitor).exists()


def nao_sou_eu(usuario) -> None:
    p = perfil_de(usuario)
    if p.autor_id:
        p.autor = None
        p.save(update_fields=["autor"])


def _parece_comigo(usuario, autor: Autor) -> bool:
    """Mesmo sobrenome e mesma inicial do nome que a conta ("Costa, S." serve)."""
    nome, sobrenome = separar_nome(usuario.get_full_name() or "")
    if not sobrenome or chave_texto(sobrenome) != chave_texto(autor.sobrenome):
        return False
    a, b = chave_texto(nome)[:1], chave_texto(autor.nome)[:1]
    return not a or not b or a == b


def sugestao(usuario, item: Item) -> Autor | None:
    """Qual dos autores da obra provavelmente é a pessoa: o seu, se já está lá; senão
    um com o seu nome."""
    autores = item.lista_autores
    meu = meu_autor(usuario)
    if meu is not None and meu in autores:
        return meu
    return next((a for a in autores if _parece_comigo(usuario, a)), None)


def autoria_no_registro(usuario, item: Item, dispensados=()) -> dict:
    """Autoria na tela do registro (adendo de 24/12/2026 à ADR 0090). `sou_autor` diz se a
    obra já está nas publicações. `parecido` é o autor da obra com o nome da conta, para o
    aviso "É você?": só se ele está livre, a pessoa não o dispensou nesta obra e, se ela já
    tem outro autor, pode trocar a grafia nesta obra."""
    autores = item.lista_autores
    meu = meu_autor(usuario)
    if meu is not None and meu in autores:
        return {"sou_autor": True, "parecido": None, "tenho_autor": True}
    parecido = None
    if item.id not in dispensados:
        parecido = next((a for a in autores
                         if _parece_comigo(usuario, a) and dono_do_autor(a) is None), None)
        if parecido is not None and meu is not None and not pode_mudar_autoria(usuario, item):
            parecido = None
    return {"sou_autor": False, "parecido": parecido, "tenho_autor": meu is not None}


def pode_mudar_autoria(usuario, item: Item) -> bool:
    """Mudar os autores de uma obra é editar o catálogo: só quem pode editar o item, ou
    quem acabou de cadastrá-lo e ainda é o único com ele."""
    if pode_editar_item(usuario, item):
        return True
    return item.criado_por_id == usuario.id and not item.registros.exists()


@transaction.atomic
def marcar_autoria(usuario, item_id: int, autor_id: int | None) -> Autor:
    """"Sou autor desta obra". Com autor_id, a pessoa escolheu seu nome na lista de
    autores; sem, ela não está na lista e entra no fim dela."""
    try:
        item = Item.objects.get(id=item_id)
    except Item.DoesNotExist:
        raise NaoEncontrado("item não encontrado") from None
    autorias = list(item.autorias.order_by("ordem", "id"))
    meu = meu_autor(usuario)
    if meu is not None and any(a.autor_id == meu.id for a in autorias) and (
            autor_id is None or autor_id == meu.id):
        return meu
    if autor_id is not None:
        alvo = next((a for a in autorias if a.autor_id == autor_id), None)
        if alvo is None:
            raise Invalido("Esse autor não está nesta obra.")
        if meu is None:
            return sou_eu(usuario, autor_id)
        # Outra grafia do seu nome nesta obra: passa a ser o seu autor, só nesta obra.
        if not pode_mudar_autoria(usuario, item):
            raise Invalido(SEM_PERMISSAO)
        if any(a.autor_id == meu.id for a in autorias):
            alvo.delete()
        else:
            alvo.autor = meu
            alvo.save(update_fields=["autor"])
        return meu
    if not pode_mudar_autoria(usuario, item):
        raise Invalido(SEM_PERMISSAO)
    if meu is None:
        nome = usuario.get_full_name().strip() or usuario.username
        meu = sou_eu(usuario, catalogo.obter_ou_criar_autor(usuario, nome).id, conferir=False)
    Autoria.objects.create(item=item, autor=meu,
                           ordem=max((a.ordem for a in autorias), default=-1) + 1)
    return meu


def assumir_sem_perguntar(usuario, item: Item) -> Autor | None:
    """Depois de "Eu escrevi": liga a pessoa à obra quando não há dúvida (o seu autor já
    está nela, a obra não tem autores, ou só um deles tem o seu nome). Devolve None
    quando é preciso perguntar."""
    autores = item.lista_autores
    meu = meu_autor(usuario)
    if meu is not None and meu in autores:
        return meu
    if not autores:
        return marcar_autoria(usuario, item.id, None) if pode_mudar_autoria(usuario, item) else None
    if meu is None:
        parecidos = [a for a in autores if _parece_comigo(usuario, a)]
        if len(parecidos) == 1 and dono_do_autor(parecidos[0]) is None:
            return sou_eu(usuario, parecidos[0].id)
    return None
