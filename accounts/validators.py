import re
from django.core.exceptions import ValidationError

_DIGIT_TRANSLATION = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
_PHONE_RE = re.compile(r'^09\d{9}$')
_POSTAL_CODE_RE = re.compile(r'^\d{10}$')


def normalize_digits(value: str) -> str:
    """Translate Persian/Arabic numerals to ASCII digits and strip whitespace."""
    if not value:
        return ''
    return re.sub(r'\s+', '', value.translate(_DIGIT_TRANSLATION))


def normalize_phone(value: str) -> str:
    """Normalize Iranian mobile numbers (e.g. +989..., 09..., Persian digits) to 09xxxxxxxxx."""
    if not value:
        return ''
    cleaned = value.translate(_DIGIT_TRANSLATION)
    cleaned = re.sub(r'[\s\-\(\)]+', '', cleaned)
    if cleaned.startswith('+98'):
        cleaned = '0' + cleaned[3:]
    elif cleaned.startswith('0098'):
        cleaned = '0' + cleaned[4:]
    elif cleaned.startswith('98') and len(cleaned) == 12:
        cleaned = '0' + cleaned[2:]
    elif cleaned.startswith('9') and len(cleaned) == 10:
        cleaned = '0' + cleaned
    return cleaned


def validate_iran_phone(value: str) -> None:
    """Validate that the normalized value is an Iranian mobile number (09xxxxxxxxx)."""
    normalized = normalize_phone(value)
    if not _PHONE_RE.match(normalized):
        raise ValidationError('شماره موبایل معتبر نیست (مثال: 09123456789).')


