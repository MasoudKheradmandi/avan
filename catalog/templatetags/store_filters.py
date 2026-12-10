import json

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from config.jalali import to_jalali_datetime

register = template.Library()

_EN_TO_FA = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
_JSON_SCRIPT_ESCAPES = {
    ord('>'): '\\u003E',
    ord('<'): '\\u003C',
    ord('&'): '\\u0026',
}


@register.simple_tag
def json_ld(data):
    """Render a dict as an XSS-safe <script type="application/ld+json"> tag."""
    if not data:
        return ''
    serialized = json.dumps(data, ensure_ascii=False).translate(_JSON_SCRIPT_ESCAPES)
    return format_html('<script type="application/ld+json">{}</script>', mark_safe(serialized))


@register.filter
def persian_digits(value):
    """Convert Western digits in value to Persian digits."""
    if value is None:
        return ''
    return str(value).translate(_EN_TO_FA)


@register.filter
def jalali_date(value, fmt='%Y/%m/%d - %H:%M'):
    """Format a Jalali or Gregorian date/datetime using jdatetime."""
    if value is None or value == '':
        return ''
    jdt = to_jalali_datetime(value)
    if jdt is None:
        return ''
    return jdt.strftime(fmt)


@register.filter
def toman(value):
    """Format an integer amount with comma separators and Persian digits."""
    if value is None or value == '':
        return '۰'
    try:
        amount = int(value)
    except (TypeError, ValueError):
        return str(value)
    return f'{amount:,}'.translate(_EN_TO_FA)
