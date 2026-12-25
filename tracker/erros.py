"""Páginas de erro em português (revisão de usabilidade antes de congelar, 25/12/2026).

Desenhadas sem contexto de request: o 404 do /admin fora das redes permitidas sai antes do
login (admin_restrito), e os processadores de contexto do app leem request.user. A página de
falha de CSRF (403_csrf.html) e a 500 já são desenhadas assim pelo Django."""
from django.http import HttpResponseForbidden, HttpResponseNotFound
from django.template.loader import get_template


def nao_encontrado(request, exception=None):
    return HttpResponseNotFound(get_template("404.html").render({}))


def sem_acesso(request, exception=None):
    return HttpResponseForbidden(get_template("403.html").render({}))
