"""Saját sablon-szűrők."""
from django import template

register = template.Library()


@register.filter
def ft(ertek):
    """Ár formázása: 189990 -> '189 990 Ft' (nem törhető szóközzel)."""
    try:
        return f"{int(ertek):,}".replace(",", "\u00a0") + "\u00a0Ft"
    except (TypeError, ValueError):
        return ertek
