from django import template

from config.jalali import to_jalali_datetime

register = template.Library()

_EN_TO_FA = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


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
