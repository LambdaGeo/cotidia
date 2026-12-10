"""Papéis de quem usa o Cotidia (ADR 0096), feitos com os grupos do Django.

- Usuário: qualquer conta. Cuida da própria lista, sessões e perfil.
- Curadoria: corrige o catálogo comum (itens, autores, veículos) e faz as mesclagens.
  Não vê os registros, as notas nem as sessões de ninguém.
- Moderação: reservado para a fila de denúncias, que ainda não existe.
- Administrador: o superusuário do Django.

Para dar um papel, o administrador põe a conta no grupo pelo /admin. Quem precisa entrar
no /admin (a curadoria, para mesclar) também precisa de "Membro da equipe" marcado.
"""

from django.contrib.auth.models import Group, Permission

CURADORIA = "Curadoria"
MODERACAO = "Moderação"

# Permissões de cada grupo, como "app.codigo". A curadoria apaga autor e veículo porque a
# mesclagem apaga os repetidos.
PERMISSOES = {
    CURADORIA: [
        "tracker.view_item", "tracker.change_item",
        "tracker.view_autoria", "tracker.add_autoria", "tracker.change_autoria",
        "tracker.delete_autoria",
        "tracker.view_autor", "tracker.change_autor", "tracker.delete_autor",
        "tracker.view_veiculo", "tracker.change_veiculo", "tracker.delete_veiculo",
    ],
    MODERACAO: ["tracker.moderar_conteudo"],
}


def e_curador(usuario) -> bool:
    """Pode corrigir qualquer item do catálogo? (Curadoria ou superusuário.)"""
    return bool(getattr(usuario, "is_authenticated", False)
                and usuario.has_perm("tracker.change_item"))


def e_moderador(usuario) -> bool:
    return bool(getattr(usuario, "is_authenticated", False)
                and usuario.has_perm("tracker.moderar_conteudo"))


def garantir_grupos(**kwargs) -> None:
    """Cria os grupos e acerta as permissões deles. Roda depois de cada migrate, então
    um banco novo já nasce com os papéis. Não mexe em quem está em cada grupo."""
    for nome, codigos in PERMISSOES.items():
        grupo, _ = Group.objects.get_or_create(name=nome)
        perms = []
        for codigo in codigos:
            app, codename = codigo.split(".", 1)
            p = Permission.objects.filter(content_type__app_label=app, codename=codename).first()
            if p is not None:
                perms.append(p)
        grupo.permissions.set(perms)
