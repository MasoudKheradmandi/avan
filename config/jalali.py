import datetime
import re

import jdatetime
from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from django.utils.translation import gettext_lazy as _

_FA_AR_TO_EN = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
_JALALI_DATE_RE = re.compile(r'^(\d{4})-(\d{1,2})-(\d{1,2})$')
_JALALI_DT_RE = re.compile(
    r'^(\d{4})-(\d{1,2})-(\d{1,2})'
    r'(?:[ T](\d{1,2}):(\d{1,2})(?::(\d{1,2})(?:\.(\d{1,6}))?)?)?$'
)


def jalali_now() -> jdatetime.datetime:
    """Return current local (Asia/Tehran) datetime as a naive jdatetime.datetime."""
    now = timezone.now()
    if timezone.is_aware(now):
        now = timezone.localtime(now)
    return jdatetime.datetime.fromgregorian(datetime=now).replace(tzinfo=None)


def jalali_today() -> jdatetime.date:
    """Return current local (Asia/Tehran) date as a jdatetime.date."""
    return jalali_now().date()


def to_jalali_datetime(value) -> jdatetime.datetime | None:
    """Normalize a Gregorian/Jalali date, datetime, or string into a naive jdatetime.datetime."""
    if value is None or value == '':
        return None

    if isinstance(value, jdatetime.datetime):
        if value.tzinfo is not None:
            greg = value.togregorian()
            if timezone.is_aware(greg):
                greg = timezone.localtime(greg)
            return jdatetime.datetime.fromgregorian(datetime=greg).replace(tzinfo=None)
        return value

    if isinstance(value, datetime.datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return jdatetime.datetime.fromgregorian(datetime=value).replace(tzinfo=None)

    if isinstance(value, jdatetime.date):
        return jdatetime.datetime(value.year, value.month, value.day)

    if isinstance(value, datetime.date):
        return jdatetime.datetime.fromgregorian(date=value)

    if isinstance(value, str):
        cleaned = value.strip().translate(_FA_AR_TO_EN).replace('/', '-')
        match = _JALALI_DT_RE.match(cleaned)
        if not match:
            raise ValidationError(
                _('“%(value)s” has an invalid Jalali datetime format. Expected YYYY-MM-DD[ HH:MM[:SS[.uuuuuu]]].'),
                code='invalid',
                params={'value': value},
            )
        year, month, day, hour, minute, second, micro = match.groups()
        microsecond = int(micro.ljust(6, '0')) if micro else 0
        try:
            return jdatetime.datetime(
                int(year),
                int(month),
                int(day),
                int(hour or 0),
                int(minute or 0),
                int(second or 0),
                microsecond,
            )
        except ValueError as exc:
            raise ValidationError(
                _('“%(value)s” is not a valid Jalali date/time.'),
                code='invalid_datetime',
                params={'value': value},
            ) from exc

    raise ValidationError(
        _('“%(value)s” cannot be converted to a Jalali datetime.'),
        code='invalid',
        params={'value': value},
    )


def format_jalali_datetime(value: jdatetime.datetime) -> str:
    """Format a jdatetime.datetime as fixed-width sortable ISO-like string."""
    return value.strftime('%Y-%m-%d %H:%M:%S.%f')


def to_jalali_date(value) -> jdatetime.date | None:
    """Normalize a Gregorian/Jalali date, datetime, or string into a jdatetime.date."""
    if value is None or value == '':
        return None

    if isinstance(value, jdatetime.datetime):
        return value.date()

    if isinstance(value, jdatetime.date):
        return value

    if isinstance(value, datetime.datetime):
        return to_jalali_datetime(value).date()

    if isinstance(value, datetime.date):
        return jdatetime.date.fromgregorian(date=value)

    if isinstance(value, str):
        cleaned = value.strip().translate(_FA_AR_TO_EN).replace('/', '-')
        match = _JALALI_DATE_RE.match(cleaned)
        if not match:
            raise ValidationError(
                'فرمت تاریخ واردشده معتبر نیست (مثال: 1375/06/15).',
                code='invalid',
            )
        year, month, day = match.groups()
        try:
            return jdatetime.date(int(year), int(month), int(day))
        except ValueError as exc:
            raise ValidationError(
                'تاریخ واردشده در تقویم شمسی معتبر نیست.',
                code='invalid_date',
            ) from exc

    raise ValidationError(
        'تاریخ واردشده معتبر نیست.',
        code='invalid',
    )


def format_jalali_date(value: jdatetime.date) -> str:
    """Format a jdatetime.date as fixed-width sortable YYYY-MM-DD string."""
    return value.strftime('%Y-%m-%d')


def convert_gregorian_str_to_jalali_str(raw_value: str | None) -> str | None:
    """Convert an existing DB Gregorian datetime string (UTC when USE_TZ) into Jalali string."""
    if raw_value is None or raw_value == '':
        return raw_value
    if not isinstance(raw_value, str):
        return format_jalali_datetime(to_jalali_datetime(raw_value))

    cleaned = raw_value.strip()
    match = _JALALI_DT_RE.match(cleaned.replace('/', '-'))
    if match and int(match.group(1)) < 1700:
        # Already a Jalali date string; normalize to canonical 26-char format.
        return format_jalali_datetime(to_jalali_datetime(cleaned))

    parsed = parse_datetime(cleaned)
    if parsed is None:
        parsed_d = parse_date(cleaned)
        if parsed_d is None:
            return raw_value
        parsed = datetime.datetime(parsed_d.year, parsed_d.month, parsed_d.day)

    if timezone.is_naive(parsed) and timezone.get_default_timezone() is not None:
        from django.conf import settings

        if settings.USE_TZ:
            parsed = parsed.replace(tzinfo=datetime.timezone.utc)

    jdt = to_jalali_datetime(parsed)
    return format_jalali_datetime(jdt)


def migrate_table_datetimes_to_jalali(schema_editor, table_name: str, columns: tuple[str, ...]) -> None:
    """Convert existing Gregorian datetime strings in a DB table to Jalali strings."""
    connection = schema_editor.connection
    quote = connection.ops.quote_name
    quoted_table = quote(table_name)
    select_cols = ', '.join([quote('id'), *(quote(col) for col in columns)])

    with connection.cursor() as cursor:
        cursor.execute(f'SELECT {select_cols} FROM {quoted_table}')
        rows = cursor.fetchall()
        for row in rows:
            pk = row[0]
            updates = []
            params = []
            for idx, col in enumerate(columns, start=1):
                raw_val = row[idx]
                converted = convert_gregorian_str_to_jalali_str(raw_val)
                if converted != raw_val:
                    updates.append(f'{quote(col)} = %s')
                    params.append(converted)
            if updates:
                params.append(pk)
                cursor.execute(
                    f'UPDATE {quoted_table} SET {", ".join(updates)} WHERE {quote("id")} = %s',
                    params,
                )


class JalaliDateFormField(forms.CharField):
    """Form field accepting and displaying Jalali dates via jdatetime."""

    default_error_messages = {
        'invalid': 'فرمت تاریخ واردشده معتبر نیست (مثال: 1375/06/15).',
    }

    def prepare_value(self, value):
        if isinstance(value, (jdatetime.date, jdatetime.datetime, datetime.date, datetime.datetime)):
            jd = to_jalali_date(value)
            return jd.strftime('%Y/%m/%d')
        return super().prepare_value(value)

    def to_python(self, value):
        if value in self.empty_values:
            return None
        if isinstance(value, (jdatetime.date, jdatetime.datetime, datetime.date, datetime.datetime)):
            return to_jalali_date(value)
        return to_jalali_date(str(value))


class JalaliDateField(models.Field):
    """Model field storing Jalali dates as sortable YYYY-MM-DD strings."""

    empty_strings_allowed = False
    description = _('Jalali Date')

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('max_length', 10)
        super().__init__(*args, **kwargs)

    def get_internal_type(self):
        return 'CharField'

    def to_python(self, value):
        return to_jalali_date(value)

    def from_db_value(self, value, expression, connection):
        if value is None or value == '':
            return None
        return to_jalali_date(value)

    def pre_save(self, model_instance, add):
        value = getattr(model_instance, self.attname)
        if value is not None and value != '':
            normalized = self.to_python(value)
            setattr(model_instance, self.attname, normalized)
            return normalized
        return super().pre_save(model_instance, add)

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if value is None or value == '':
            return None
        return format_jalali_date(self.to_python(value))

    def value_to_string(self, obj):
        val = self.value_from_object(obj)
        if val is None or val == '':
            return ''
        return format_jalali_date(self.to_python(val))

    def formfield(self, **kwargs):
        defaults = {'form_class': JalaliDateFormField}
        defaults.update(kwargs)
        return super().formfield(**defaults)


class JalaliDateTimeFormField(forms.CharField):
    """Form field accepting and displaying Jalali datetimes via jdatetime."""

    default_error_messages = {
        'invalid': _('Enter a valid Jalali date/time (e.g. 1405-09-17 14:30:00).'),
    }

    def prepare_value(self, value):
        if isinstance(value, (jdatetime.datetime, datetime.datetime)):
            jdt = to_jalali_datetime(value)
            return jdt.strftime('%Y-%m-%d %H:%M:%S')
        return super().prepare_value(value)

    def to_python(self, value):
        if value in self.empty_values:
            return None
        if isinstance(value, (jdatetime.datetime, datetime.datetime, jdatetime.date, datetime.date)):
            return to_jalali_datetime(value)
        return to_jalali_datetime(str(value))


class JalaliDateTimeField(models.Field):
    """Model field storing Jalali datetimes as sortable YYYY-MM-DD HH:MM:SS.ffffff strings."""

    empty_strings_allowed = False
    description = _('Jalali Date (with time)')

    def __init__(self, *args, auto_now=False, auto_now_add=False, **kwargs):
        self.auto_now = auto_now
        self.auto_now_add = auto_now_add
        if auto_now or auto_now_add:
            kwargs['editable'] = False
            kwargs['blank'] = True
        kwargs.setdefault('max_length', 26)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        if self.auto_now:
            kwargs['auto_now'] = True
        if self.auto_now_add:
            kwargs['auto_now_add'] = True
        if self.auto_now or self.auto_now_add:
            kwargs.pop('editable', None)
            kwargs.pop('blank', None)
        return name, path, args, kwargs

    def get_internal_type(self):
        return 'CharField'

    def to_python(self, value):
        return to_jalali_datetime(value)

    def from_db_value(self, value, expression, connection):
        if value is None or value == '':
            return None
        return to_jalali_datetime(value)

    def pre_save(self, model_instance, add):
        if self.auto_now or (self.auto_now_add and add):
            value = jalali_now()
            setattr(model_instance, self.attname, value)
            return value
        value = getattr(model_instance, self.attname)
        if value is not None:
            normalized = self.to_python(value)
            setattr(model_instance, self.attname, normalized)
            return normalized
        return super().pre_save(model_instance, add)

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if value is None or value == '':
            return None
        return format_jalali_datetime(self.to_python(value))

    def value_to_string(self, obj):
        val = self.value_from_object(obj)
        if val is None:
            return ''
        return format_jalali_datetime(self.to_python(val))

    def formfield(self, **kwargs):
        defaults = {'form_class': JalaliDateTimeFormField}
        defaults.update(kwargs)
        return super().formfield(**defaults)


class JalaliDateFieldListFilter(admin.FieldListFilter):
    """Django Admin sidebar filter using Jalali calendar boundaries."""

    def __init__(self, field, request, params, model, model_admin, field_path):
        self.field_generic = f'{field_path}__'
        self.date_params = {
            k: v[-1] for k, v in params.items() if k.startswith(self.field_generic)
        }

        now = jalali_now()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + jdatetime.timedelta(days=1)
        if today.month == 12:
            next_month = today.replace(year=today.year + 1, month=1, day=1)
        else:
            next_month = today.replace(month=today.month + 1, day=1)
        next_year = today.replace(year=today.year + 1, month=1, day=1)

        self.lookup_kwarg_since = f'{field_path}__gte'
        self.lookup_kwarg_until = f'{field_path}__lt'
        self.links = (
            (_('Any date'), {}),
            (
                _('Today'),
                {
                    self.lookup_kwarg_since: format_jalali_datetime(today),
                    self.lookup_kwarg_until: format_jalali_datetime(tomorrow),
                },
            ),
            (
                _('Past 7 days'),
                {
                    self.lookup_kwarg_since: format_jalali_datetime(today - jdatetime.timedelta(days=7)),
                    self.lookup_kwarg_until: format_jalali_datetime(tomorrow),
                },
            ),
            (
                _('This month'),
                {
                    self.lookup_kwarg_since: format_jalali_datetime(today.replace(day=1)),
                    self.lookup_kwarg_until: format_jalali_datetime(next_month),
                },
            ),
            (
                _('This year'),
                {
                    self.lookup_kwarg_since: format_jalali_datetime(today.replace(month=1, day=1)),
                    self.lookup_kwarg_until: format_jalali_datetime(next_year),
                },
            ),
        )
        if field.null:
            self.lookup_kwarg_isnull = f'{field_path}__isnull'
            self.links += (
                (_('No date'), {f'{self.field_generic}isnull': 'True'}),
                (_('Has date'), {f'{self.field_generic}isnull': 'False'}),
            )
        super().__init__(field, request, params, model, model_admin, field_path)

    def expected_parameters(self):
        params = [self.lookup_kwarg_since, self.lookup_kwarg_until]
        if self.field.null:
            params.append(self.lookup_kwarg_isnull)
        return params

    def get_facet_counts(self, pk_attname, filtered_qs):
        return {
            f'{i}__c': models.Count(pk_attname, filter=models.Q(**param_dict))
            for i, (_, param_dict) in enumerate(self.links)
        }

    def choices(self, changelist):
        add_facets = changelist.add_facets
        facet_counts = self.get_facet_queryset(changelist) if add_facets else None
        for i, (title, param_dict) in enumerate(self.links):
            param_dict_str = {key: str(value) for key, value in param_dict.items()}
            if add_facets:
                count = facet_counts[f'{i}__c']
                title = f'{title} ({count})'
            yield {
                'selected': self.date_params == param_dict_str,
                'query_string': changelist.get_query_string(
                    param_dict_str, [self.field_generic]
                ),
                'display': title,
            }


admin.filters.FieldListFilter.register(
    lambda f: isinstance(f, JalaliDateTimeField),
    JalaliDateFieldListFilter,
    take_priority=True,
)
