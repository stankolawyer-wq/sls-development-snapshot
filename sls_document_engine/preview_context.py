"""Preview Context Engine for SLS Document Platform.

Sprint 5.5B Stage 2.3B.

Builds a JSON-serializable preview of canonical context and marker resolution.
It does not render or save DOCX files and does not execute expressions or
transforms reserved for Sprint 5.5C.
"""
from __future__ import annotations

from typing import Any, Mapping

from .context_provider import canonical_context, source_label
from .enterprise_validation import validate_enterprise_scenario
from .mapping_engine import mapping_plan_json, resolve_mapping_value


_EMPTY_VALUES = (None, "", [], {})


def _safe_json_value(value: Any) -> Any:
    """Convert common model/context values into predictable JSON values."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Mapping):
        return {str(key): _safe_json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_safe_json_value(item) for item in value]
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:
            pass
    return str(value)


def build_preview_context(
    definition: Mapping[str, Any],
    marker_report: Mapping[str, Any],
    *,
    object_type: str = "",
    source_obj: Any = None,
    manual_data: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolve every DOCX marker against canonical SLS context."""
    manual_data = dict(manual_data or {})
    context = canonical_context(object_type, source_obj) if object_type and source_obj is not None else {}
    markers = marker_report.get("docx_markers") or marker_report.get("markers") or []
    plan = mapping_plan_json(markers, definition, include_suggestions=True)

    rows: list[dict[str, Any]] = []
    resolved_count = 0
    unresolved_count = 0

    for entry in plan.get("entries", []):
        value = resolve_mapping_value(entry, context, manual_data)
        status = str(entry.get("status") or "unmapped")
        resolved = value not in _EMPTY_VALUES

        # Computed expressions and transforms are deliberately not executed yet.
        reason = ""
        if status == "computed" and not resolved:
            reason = "Обчислення буде виконуватись Enterprise Document Engine."
        elif status == "unmapped":
            reason = "Маркер не має налаштованого зіставлення."
        elif status == "invalid":
            reason = "Зіставлення позначене як некоректне."
        elif status == "manual" and not resolved:
            reason = "Потрібне ручне значення."
        elif not resolved:
            reason = "Значення не знайдено у вибраному джерелі."

        if resolved:
            resolved_count += 1
        else:
            unresolved_count += 1

        rows.append({
            "marker": entry.get("marker", ""),
            "label": entry.get("label", ""),
            "status": status,
            "source": entry.get("source", ""),
            "field": entry.get("field", ""),
            "transform": entry.get("transform", ""),
            "required": bool(entry.get("required", False)),
            "resolved": resolved,
            "value": _safe_json_value(value),
            "reason": reason,
            "issues": entry.get("issues", []),
        })

    validation = validate_enterprise_scenario(definition, marker_report, mode="preview")
    source_caption = source_label(object_type, source_obj) if object_type and source_obj is not None else ""

    return {
        "scenario": str(definition.get("code") or ""),
        "object_type": object_type,
        "object_id": str(getattr(source_obj, "pk", "") or ""),
        "source_label": source_caption,
        "context": _safe_json_value(context),
        "mapping_plan": plan,
        "markers": rows,
        "unresolved_markers": [row["marker"] for row in rows if not row["resolved"]],
        "resolved_values": {
            row["marker"]: row["value"]
            for row in rows
            if row["resolved"]
        },
        "summary": {
            "total": len(rows),
            "resolved": resolved_count,
            "unresolved": unresolved_count,
            "manual_supplied": sum(
                1 for row in rows
                if row["status"] == "manual" and row["resolved"]
            ),
        },
        "validation": validation,
        "ready_for_preview": bool(validation.get("ready_for_preview")) and unresolved_count == 0,
    }
