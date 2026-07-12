from __future__ import annotations

from typing import Any

from django.apps import apps
from django.db.models import Q


SCOPE_MODELS = {
    "case": ("cases.Case",),
    "client": ("clients.Client",),
    "document": (
        "documents.Document",
        "client_documents.ClientDocument",
    ),
    "contract": ("contracts.Contract",),
    "service": ("legal_services.LegalService",),
}


def _model(scope: str):
    for label in SCOPE_MODELS.get(scope, ()):
        try:
            model = apps.get_model(label)
        except LookupError:
            continue
        if model is not None:
            return model
    return None


def _display(instance, field_name: str) -> str:
    method = getattr(instance, f"get_{field_name}_display", None)
    if callable(method):
        try:
            return str(method() or "")
        except Exception:
            pass
    return str(getattr(instance, field_name, "") or "")


def _metadata(instance, scope: str) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if scope == "case":
        data["role"] = _display(instance, "status")
        data["stage"] = _display(instance, "stage")
        for name in ("case_number", "court_case_number", "number"):
            value = getattr(instance, name, None)
            if value:
                data["case_number"] = str(value)
                break
    elif scope == "client":
        for name in ("phone", "email"):
            value = getattr(instance, name, None)
            if value:
                data[name] = str(value)
    elif scope == "document":
        for name in ("title", "name", "filename"):
            value = getattr(instance, name, None)
            if value:
                data["title"] = str(value)
                break
    return data


def search_context(
    *,
    scope: str,
    query: str,
    limit: int = 20,
) -> list[dict[str, Any]]:
    model = _model(scope)
    if model is None:
        return []

    queryset = model._default_manager.all().order_by("-pk")
    query = str(query or "").strip()

    if query:
        condition = Q()
        searchable = 0
        for field in model._meta.concrete_fields:
            if field.get_internal_type() not in {
                "CharField", "TextField", "EmailField",
            }:
                continue
            condition |= Q(**{f"{field.name}__icontains": query})
            searchable += 1
        if searchable:
            queryset = queryset.filter(condition)

    return [
        {
            "id": item.pk,
            "scope": scope,
            "label": str(item),
            "metadata": _metadata(item, scope),
        }
        for item in queryset[:limit]
    ]
