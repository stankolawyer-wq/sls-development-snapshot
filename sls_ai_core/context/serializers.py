from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any

from django.db.models import Model


def safe_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (list, tuple, set)):
        return [safe_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): safe_value(item) for key, item in value.items()}
    if isinstance(value, Model):
        return {
            "model": value._meta.label_lower,
            "id": value.pk,
            "label": str(value),
        }
    return str(value)


def model_snapshot(instance: Model, *, include_fields: set[str] | None = None) -> dict[str, Any]:
    data: dict[str, Any] = {
        "_model": instance._meta.label_lower,
        "_id": instance.pk,
        "_label": str(instance),
    }
    for field in instance._meta.concrete_fields:
        if field.primary_key:
            continue
        if include_fields is not None and field.name not in include_fields:
            continue
        if field.name.lower() in {
            "password", "token", "secret", "api_key", "private_key"
        }:
            continue
        try:
            value = getattr(instance, field.name)
        except Exception:
            continue
        data[field.name] = safe_value(value)
    return data
