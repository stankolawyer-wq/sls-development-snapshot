"""Unified presentation formatting for SLS.

These filters affect display only. Stored Decimal/date/time values are never
changed.
"""
from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from django import template
from django.utils import timezone

register = template.Library()

_NBSP = "\u00a0"


def _decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value).replace(" ", "").replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _group_integer(integer: str) -> str:
    sign = ""
    if integer.startswith("-"):
        sign, integer = "-", integer[1:]
    grouped = f"{int(integer or '0'):,}".replace(",", _NBSP)
    return sign + grouped


@register.filter(name="sls_money")
def sls_money(value: Any, currency: str = "грн") -> str:
    """Format money with at most two kopeck digits."""
    number = _decimal(value)
    if number is None:
        return "—"

    number = number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    raw = format(number, "f")
    integer, fraction = raw.split(".", 1)
    fraction = fraction.rstrip("0")
    rendered = _group_integer(integer)
    if fraction:
        rendered += "," + fraction
    return f"{rendered}{_NBSP}{currency}" if currency else rendered


@register.filter(name="sls_decimal")
def sls_decimal(value: Any, places: int | str = 2) -> str:
    """Format a general decimal without insignificant zeroes."""
    number = _decimal(value)
    if number is None:
        return "—"
    try:
        places_int = max(0, min(8, int(places)))
    except (TypeError, ValueError):
        places_int = 2
    quantum = Decimal("1") if places_int == 0 else Decimal("1." + ("0" * places_int))
    number = number.quantize(quantum, rounding=ROUND_HALF_UP)
    raw = format(number, "f")
    if "." in raw:
        integer, fraction = raw.split(".", 1)
        fraction = fraction.rstrip("0")
    else:
        integer, fraction = raw, ""
    rendered = _group_integer(integer)
    return rendered + ("," + fraction if fraction else "")


@register.filter(name="sls_percent")
def sls_percent(value: Any, places: int | str = 2) -> str:
    rendered = sls_decimal(value, places)
    return "—" if rendered == "—" else f"{rendered}{_NBSP}%"


@register.filter(name="sls_integer")
def sls_integer(value: Any) -> str:
    number = _decimal(value)
    if number is None:
        return "—"
    rounded = number.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return _group_integer(str(int(rounded)))


@register.filter(name="sls_time")
def sls_time(value: Any) -> str:
    """Render time as HH:MM, never with seconds."""
    if value in (None, ""):
        return "—"
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return value.strftime("%H:%M")
    if isinstance(value, time):
        return value.strftime("%H:%M")
    text = str(value).strip()
    for fmt in ("%H:%M:%S.%f", "%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(text, fmt).strftime("%H:%M")
        except ValueError:
            pass
    return text[:5] if len(text) >= 5 else text


@register.filter(name="sls_date")
def sls_date(value: Any) -> str:
    """Render dates as DD.MM.YYYY."""
    if value in (None, ""):
        return "—"
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return value.strftime("%d.%m.%Y")
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).strftime("%d.%m.%Y")
        except ValueError:
            pass
    return text


@register.filter(name="sls_datetime")
def sls_datetime(value: Any) -> str:
    if value in (None, ""):
        return "—"
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return value.strftime("%d.%m.%Y %H:%M")
    return str(value)
