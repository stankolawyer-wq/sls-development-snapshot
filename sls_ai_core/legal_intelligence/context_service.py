from __future__ import annotations

from typing import Any

from django.apps import apps
from django.db.models import Model


class LegalContextError(RuntimeError):
    pass


CASE_MODELS = ("cases.Case",)
RELATED_MODEL_CANDIDATES = {
    "hearings": ("hearings.Hearing",),
    "tasks": ("tasks.Task",),
    "documents": ("documents.Document", "client_documents.ClientDocument"),
    "payments": ("payments.Payment",),
    "contracts": ("contracts.Contract",),
}


def _model(label_candidates):
    for label in label_candidates:
        try:
            model = apps.get_model(label)
        except LookupError:
            continue
        if model is not None:
            return model
    return None


def _choice_display(instance: Model, field_name: str) -> str:
    method = getattr(instance, f"get_{field_name}_display", None)
    if callable(method):
        try:
            return str(method() or "")
        except Exception:
            pass
    value = getattr(instance, field_name, "")
    return str(value or "")


def _safe_instance(instance: Model) -> dict[str, Any]:
    data = {
        "_model": instance._meta.label_lower,
        "_id": instance.pk,
        "_label": str(instance),
    }
    for field in instance._meta.concrete_fields:
        if field.primary_key:
            continue
        if field.name.lower() in {
            "password", "token", "secret", "api_key", "private_key"
        }:
            continue
        try:
            value = getattr(instance, field.name)
        except Exception:
            continue
        if isinstance(value, Model):
            value = {"id": value.pk, "label": str(value)}
        elif hasattr(value, "isoformat"):
            try:
                value = value.isoformat()
            except Exception:
                value = str(value)
        elif value is not None and not isinstance(
            value, (str, int, float, bool, list, dict)
        ):
            value = str(value)
        data[field.name] = value
    return data


def _case_snapshot(case: Model) -> dict[str, Any]:
    data = _safe_instance(case)

    # Case.status is the client's procedural role, not the case stage.
    data["procedural_role_code"] = str(getattr(case, "status", "") or "")
    data["procedural_role_display"] = _choice_display(case, "status")

    # Case.stage is the actual procedural stage.
    data["stage_code"] = str(getattr(case, "stage", "") or "")
    data["stage_display"] = _choice_display(case, "stage")

    data["archive_status_code"] = str(
        getattr(case, "archive_status", "") or ""
    )
    data["archive_status_display"] = _choice_display(
        case,
        "archive_status",
    )
    data["result_code"] = str(getattr(case, "result", "") or "")
    data["result_display"] = _choice_display(case, "result")

    return data


def _related_items(case, model, limit=100):
    if model is None:
        return []

    candidates = []
    for field in model._meta.fields:
        if not getattr(field, "is_relation", False):
            continue
        related = getattr(field, "related_model", None)
        if related is case.__class__:
            candidates.append(field.name)

    for field_name in candidates:
        try:
            queryset = model._default_manager.filter(
                **{field_name: case}
            )[:limit]
            return [_safe_instance(item) for item in queryset]
        except Exception:
            continue
    return []


def build_case_legal_context(case_id: Any) -> dict[str, Any]:
    Case = _model(CASE_MODELS)
    if Case is None:
        raise LegalContextError("Модель судової справи не знайдена.")

    try:
        case = Case._default_manager.get(pk=case_id)
    except Exception as exc:
        raise LegalContextError(
            f"Судову справу з ID {case_id} не знайдено."
        ) from exc

    case_data = _case_snapshot(case)
    context = {
        "scope": "case",
        "case": case_data,
        "case_semantics": {
            "procedural_role": {
                "code": case_data.get("procedural_role_code", ""),
                "display": case_data.get("procedural_role_display", ""),
                "meaning": "Процесуальна роль клієнта у справі",
            },
            "stage": {
                "code": case_data.get("stage_code", ""),
                "display": case_data.get("stage_display", ""),
                "meaning": "Поточна стадія судового розгляду",
            },
            "archive_status": {
                "code": case_data.get("archive_status_code", ""),
                "display": case_data.get("archive_status_display", ""),
            },
            "result": {
                "code": case_data.get("result_code", ""),
                "display": case_data.get("result_display", ""),
            },
        },
        "related": {},
        "sources": ["case: SLS database"],
        "missing": [],
    }

    for key, candidates in RELATED_MODEL_CANDIDATES.items():
        model = _model(candidates)
        items = _related_items(case, model)
        context["related"][key] = items
        if items:
            context["sources"].append(
                f"{key}: {len(items)} SLS records"
            )
        else:
            context["missing"].append(key)

    return context


def search_cases(query: str, limit: int = 20) -> list[dict[str, Any]]:
    Case = _model(CASE_MODELS)
    if Case is None:
        return []

    query = (query or "").strip()
    queryset = Case._default_manager.all().order_by("-pk")

    if query:
        from django.db.models import Q

        search = Q()
        for field in Case._meta.fields:
            if field.get_internal_type() not in {
                "CharField", "TextField"
            }:
                continue
            search |= Q(**{f"{field.name}__icontains": query})
        queryset = queryset.filter(search)

    result = []
    for item in queryset[:limit]:
        result.append({
            "id": item.pk,
            "label": str(item),
            "procedural_role": _choice_display(item, "status"),
            "stage": _choice_display(item, "stage"),
        })
    return result
