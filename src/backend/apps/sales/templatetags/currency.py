from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


@register.filter
def rupiah(value):
    try:
        number = Decimal(str(value if value is not None else 0))
    except (InvalidOperation, TypeError, ValueError):
        number = Decimal('0.00')

    formatted = f"{number:,.2f}"

    formatted = (
        formatted
        .replace(',', '#')
        .replace('.', ',')
        .replace('#', '.')
    )

    return f"Rp {formatted}"