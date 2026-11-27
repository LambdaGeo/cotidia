"""Páginas web. As views só traduzem HTTP <-> serviços; as regras ficam em servicos.py."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import servicos
from .forms import AdicionarForm, CadastroForm, RegistroForm, TokenForm
from .models import Item, Registro, Status, Topico, Visibilidade


def inicio(request):
    return redirect("meus_itens" if request.user.is_authenticated else "entrar")


def cadastro(request):
    form = CadastroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("meus_itens")
    return render(request, "registration/cadastro.html", {"form": form})


@login_required
def meus_itens(request):
    status = request.GET.get("status") or None
    topico = request.GET.get("topico") or None
    texto = request.GET.get("q") or None
    contagem = dict(
        Registro.objects.filter(usuario=request.user)
        .values_list("status")
        .annotate(n=Count("id"))
    )
    topicos = Topico.objects.filter(registros__usuario=request.user).distinct()
    return render(
        request,
        "tracker/meus_itens.html",
        {
            "registros": servicos.meus_registros(request.user, status, topico, texto),
            "form": AdicionarForm(),
            "abas": [(v, rotulo, contagem.get(v, 0)) for v, rotulo in Status.choices],
            "total": sum(contagem.values()),
            "status_atual": status,
            "topico_atual": topico,
            "texto": texto or "",
            "topicos": topicos,
        },
    )


@login_required
@require_POST
def adicionar(request):
    form = AdicionarForm(request.POST)
    if form.is_valid():
        d = form.cleaned_data
        try:
            registro, criado = servicos.adicionar(
                request.user,
                d["doi_ou_url"],
                titulo=d["titulo"],
                tipo=d["tipo"] or None,
                status=d["status"],
                visibilidade=d["visibilidade"],
                topicos=servicos.topicos_de_texto(d["topicos"]),
            )
        except servicos.Invalido as e:
            messages.error(request, str(e))
            return redirect("meus_itens")
        if criado:
            messages.success(request, f"“{registro.item.titulo}” adicionado.")
        else:
            messages.info(request, "Esse item já estava na sua lista.")
        return redirect("editar_registro", registro.id)
    messages.error(request, "Confira os campos do formulário.")
    return redirect("meus_itens")


def _meu_registro_ou_404(request, registro_id):
    try:
        return servicos.meu_registro(request.user, registro_id)
    except servicos.NaoEncontrado:
        raise Http404 from None


@login_required
def editar_registro(request, registro_id):
    registro = _meu_registro_ou_404(request, registro_id)
    form = RegistroForm(request.POST or None, instance=registro)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        servicos.atualizar_registro(
            request.user,
            registro.id,
            status=d["status"],
            avaliacao=d["avaliacao"],
            limpar_avaliacao=d["avaliacao"] is None,
            notas=d["notas"],
            visibilidade=d["visibilidade"],
            topicos=servicos.topicos_de_texto(d["topicos_texto"]),
        )
        messages.success(request, "Registro salvo.")
        return redirect("meus_itens")
    return render(request, "tracker/editar_registro.html", {"form": form, "registro": registro})


@login_required
@require_POST
def remover_registro(request, registro_id):
    _meu_registro_ou_404(request, registro_id)
    servicos.remover_registro(request.user, registro_id)
    messages.success(request, "Registro removido.")
    return redirect("meus_itens")


def detalhe_item(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    publicos = item.registros.filter(visibilidade=Visibilidade.PUBLICO).select_related("usuario")
    meu = (
        item.registros.filter(usuario=request.user).first()
        if request.user.is_authenticated
        else None
    )
    return render(
        request,
        "tracker/item.html",
        {
            "item": item,
            "avaliacoes": servicos.avaliacoes_publicas(item),
            "publicos": publicos,
            "meu": meu,
        },
    )


@login_required
def feed(request):
    return render(request, "tracker/feed.html", {"registros": servicos.feed(request.user)})


def perfil(request, username):
    try:
        p = servicos.perfil_publico(username)
    except servicos.NaoEncontrado:
        raise Http404 from None
    grupos = [(rotulo, [r for r in p.registros if r.status == v]) for v, rotulo in Status.choices]
    autenticado = request.user.is_authenticated
    return render(
        request,
        "tracker/perfil.html",
        {
            "perfil": p,
            "grupos": grupos,
            "eh_eu": autenticado and request.user == p.usuario,
            "sigo": autenticado and servicos.segue(request.user, p.usuario),
        },
    )


@login_required
@require_POST
def seguir(request, username):
    try:
        if request.POST.get("acao") == "deixar":
            servicos.deixar_de_seguir(request.user, username)
        else:
            servicos.seguir(request.user, username)
    except servicos.NaoEncontrado:
        raise Http404 from None
    except servicos.Invalido as e:
        messages.error(request, str(e))
    return redirect("perfil", username)


@login_required
def tokens(request):
    form = TokenForm(request.POST or None)
    novo = None
    if request.method == "POST" and form.is_valid():
        _, novo = servicos.criar_token(request.user, form.cleaned_data["nome"])
        form = TokenForm()
    return render(
        request,
        "tracker/tokens.html",
        {
            "form": form,
            "novo": novo,
            "tokens": request.user.tokens.all(),
            "url_mcp": request.build_absolute_uri("/mcp/"),
        },
    )


@login_required
@require_POST
def revogar_token(request, token_id):
    try:
        servicos.revogar_token(request.user, token_id)
    except servicos.NaoEncontrado:
        raise Http404 from None
    messages.success(request, "Token revogado.")
    return redirect("tokens")
