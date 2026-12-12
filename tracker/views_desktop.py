"""Páginas que só existem no app desktop (ADRs 0022 e 0023)."""

import datetime as dt

from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import desktop
from .recursos import requer_recurso
from .rotulos import SemDoisPontos


class ConfiguracoesForm(SemDoisPontos, forms.Form):
    pasta_sincronizada = forms.CharField(
        label="Pasta sincronizada", required=False, max_length=1000,
        help_text="Uma pasta do Google Drive, Dropbox, iCloud ou OneDrive. O app guarda nela "
                  "uma cópia do banco, o backup diário e a trava contra abrir em dois "
                  "computadores. Vazio: só neste computador.")
    pasta_obsidian = forms.CharField(
        label="Cofre do Obsidian", required=False, max_length=1000,
        help_text="As coleções aparecem em “Cotidia/” dentro dela, em Markdown, "
                  "só para leitura. Vazio: sem espelho.")

    def clean_pasta_sincronizada(self):
        return self._pasta("pasta_sincronizada")

    def clean_pasta_obsidian(self):
        return self._pasta("pasta_obsidian")

    def _pasta(self, campo):
        try:
            return desktop.validar_pasta(self.cleaned_data[campo])
        except ValueError as e:
            raise forms.ValidationError(str(e)) from None


def _quando(iso: str) -> str:
    if not iso:
        return ""
    return f"{timezone.localtime(dt.datetime.fromisoformat(iso)):%d/%m %H:%M}"


@requer_recurso("desktop")
def configuracoes(request):
    estado = desktop.ESTADO
    if estado is None:  # Django em modo desktop sem o lançador (testes)
        estado = desktop.Estado(local=desktop.pasta_local(), config=desktop.Config())
    cfg = estado.config
    form = ConfiguracoesForm(request.POST or None, initial={
        "pasta_sincronizada": cfg.pasta_sincronizada, "pasta_obsidian": cfg.pasta_obsidian})
    if request.method == "POST" and form.is_valid():
        nova_sinc = form.cleaned_data["pasta_sincronizada"]
        mudou_sinc = nova_sinc != cfg.pasta_sincronizada
        cfg.pasta_sincronizada = nova_sinc
        cfg.pasta_obsidian = form.cleaned_data["pasta_obsidian"]
        cfg.salvar(estado.local)
        estado.sujo_espelho = True  # o espelho vale na hora
        resultado = desktop.trocar_pasta_sincronizada(estado) if mudou_sinc else ""
        if resultado == "ativa":
            messages.success(request, "Configurações salvas. A sincronização começou: o banco "
                                      "aparece na pasta em alguns segundos.")
        elif resultado == "reabrir":
            messages.info(request, "Configurações salvas. Essa pasta já tem dados de outro "
                                   "computador: encerre e abra o app para trazê-los.")
        elif resultado == "ocupada":
            messages.warning(request, "Configurações salvas, mas o app está aberto em outro "
                                      "computador com essa pasta. Feche lá e reabra o app aqui.")
        else:
            messages.success(request, "Configurações salvas.")
        return redirect("desktop_configuracoes")
    s = estado.sincronizador
    return render(request, "tracker/desktop_configuracoes.html", {
        "form": form, "estado": estado, "sincronizando": s is not None,
        "ultimo_envio": _quando(s.ultimo_envio) if s else "",
        "primeira": request.GET.get("primeira") == "1",
        "porta": estado.porta or cfg.porta,
    })


@requer_recurso("desktop")
@require_POST
def encerrar(request):
    estado = desktop.ESTADO
    if estado is not None and callable(estado.encerrar):
        estado.encerrar()
    return render(request, "tracker/desktop_encerrado.html")
