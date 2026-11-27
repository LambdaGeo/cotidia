from django import template

from ..estudo import horas as _horas

register = template.Library()


@register.filter
def horas(minutos):
    """Minutos em texto curto: 125 -> '2h05'."""
    return _horas(int(minutos or 0))


@register.filter
def de(dicionario, chave):
    """Lê um dicionário no template: {{ tempos|de:r.id }}."""
    return (dicionario or {}).get(chave, 0)
