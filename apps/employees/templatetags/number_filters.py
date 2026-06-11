from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()

@register.filter
def dot_format(value, decimals=2):
    """Format numeric values with a dot decimal separator.

    Always returns a string with the requested number of decimal places.
    This bypasses locale-specific decimal separators like Arabic comma formatting.
    """
    if value is None:
        return value

    try:
        decimals = int(decimals)
    except (TypeError, ValueError):
        decimals = 2

    text_value = str(value).strip()
    if not text_value:
        return text_value

    arabic_digits = {
        '\u0660': '0', '\u0661': '1', '\u0662': '2', '\u0663': '3', '\u0664': '4',
        '\u0665': '5', '\u0666': '6', '\u0667': '7', '\u0668': '8', '\u0669': '9',
        '\u06F0': '0', '\u06F1': '1', '\u06F2': '2', '\u06F3': '3', '\u06F4': '4',
        '\u06F5': '5', '\u06F6': '6', '\u06F7': '7', '\u06F8': '8', '\u06F9': '9',
    }

    normalized = ''.join(arabic_digits.get(ch, ch) for ch in text_value)
    normalized = normalized.replace('،', '.')
    normalized = normalized.replace(',', '.')
    normalized = normalized.replace(' ', '')

    try:
        number = Decimal(normalized)
    except (InvalidOperation, TypeError, ValueError):
        return value

    format_string = f"{{0:.{decimals}f}}"
    return format_string.format(number)
