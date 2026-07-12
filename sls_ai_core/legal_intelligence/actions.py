from __future__ import annotations

from typing import Any

from django.apps import apps


class LegalActionError(RuntimeError):
    pass


def _task_model():
    for label in ("tasks.Task",):
        try:
            model = apps.get_model(label)
        except LookupError:
            continue
        if model is not None:
            return model
    return None


def preview_create_task(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "action": "create_task",
        "case_id": payload.get("case_id"),
        "title": payload.get("title"),
        "description": payload.get("description", ""),
        "status": "preview",
    }


def execute_create_task(payload: dict[str, Any]) -> dict[str, Any]:
    Task = _task_model()
    if Task is None:
        raise LegalActionError("Модель задач SLS не знайдена.")

    fields = {field.name for field in Task._meta.fields}
    values = {}

    title = str(payload.get("title") or "").strip()
    if not title:
        raise LegalActionError("Назва задачі обов'язкова.")

    for candidate in ("title", "name", "subject"):
        if candidate in fields:
            values[candidate] = title
            break
    else:
        raise LegalActionError("У моделі Task не знайдено поле назви.")

    description = str(payload.get("description") or "")
    for candidate in ("description", "notes", "details"):
        if candidate in fields:
            values[candidate] = description
            break

    case_id = payload.get("case_id")
    for candidate in ("case", "court_case"):
        if candidate in fields and case_id:
            values[f"{candidate}_id"] = case_id
            break

    item = Task._default_manager.create(**values)
    return {
        "ok": True,
        "model": item._meta.label_lower,
        "id": item.pk,
        "label": str(item),
    }
