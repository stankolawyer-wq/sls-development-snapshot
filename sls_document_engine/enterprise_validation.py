"""Enterprise validation engine for SLS document scenarios.

Sprint 5.5B Stage 2.3A.

The module combines structural Scenario Engine validation, DOCX marker coverage
and Mapping Engine diagnostics into one stable validation report.  It has no
view/session/persistence dependencies and can be reused by Wizard, Designer,
Preview API and the future Document Engine.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping

from .docx_marker_service import normalize_marker
from .mapping_engine import mapping_plan_json
from .scenario_engine import SUPPORTED_FIELD_TYPES, validate_scenario


@dataclass(frozen=True)
class EnterpriseValidationIssue:
    level: str
    code: str
    path: str
    message: str
    marker: str = ""
    blocking_preview: bool = False
    blocking_generation: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _iter_groups(definition: Mapping[str, Any]) -> Iterable[tuple[int, Mapping[str, Any]]]:
    for index, group in enumerate(definition.get("groups", []) or []):
        if isinstance(group, Mapping):
            yield index, group


def _iter_fields(definition: Mapping[str, Any]) -> Iterable[tuple[int, int, Mapping[str, Any]]]:
    for group_index, group in _iter_groups(definition):
        for field_index, item in enumerate(group.get("fields", []) or []):
            if isinstance(item, Mapping):
                yield group_index, field_index, item


def _issue(
    level: str,
    code: str,
    path: str,
    message: str,
    *,
    marker: str = "",
    preview: bool = False,
    generation: bool = False,
) -> EnterpriseValidationIssue:
    return EnterpriseValidationIssue(
        level=level,
        code=code,
        path=path,
        message=message,
        marker=marker,
        blocking_preview=preview,
        blocking_generation=generation,
    )


def _deduplicate(issues: Iterable[EnterpriseValidationIssue]) -> list[EnterpriseValidationIssue]:
    result: list[EnterpriseValidationIssue] = []
    seen: set[tuple[Any, ...]] = set()
    for item in issues:
        key = (
            item.level,
            item.code,
            item.path,
            item.message,
            item.marker,
            item.blocking_preview,
            item.blocking_generation,
        )
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def _mapping_rows(definition: Mapping[str, Any]) -> list[tuple[str, Any]]:
    render = definition.get("render", {}) or {}
    scalars = render.get("scalars", {}) or {}
    if not isinstance(scalars, Mapping):
        return []
    return [(normalize_marker(marker), payload) for marker, payload in scalars.items() if normalize_marker(marker)]


def validate_enterprise_scenario(
    definition: Mapping[str, Any],
    marker_report: Mapping[str, Any] | None = None,
    *,
    mode: str = "draft",
    include_suggestions: bool = True,
) -> dict[str, Any]:
    """Return a stable enterprise validation report.

    Modes:
    - ``draft``: incomplete data is reported mostly as warnings;
    - ``preview``: template and unresolved required mappings block preview;
    - ``generation``: every unresolved/invalid DOCX marker blocks generation.
    """
    if mode not in {"draft", "preview", "generation"}:
        raise ValueError("mode must be draft, preview or generation")

    report = dict(marker_report or {})
    markers = list(report.get("docx_markers") or report.get("markers") or [])
    plan = mapping_plan_json(markers, definition, include_suggestions=include_suggestions)
    issues: list[EnterpriseValidationIssue] = []

    # Scenario Engine contract.
    for item in validate_scenario(definition):
        level = str(item.level)
        blocking = level == "error"
        issues.append(
            _issue(
                level,
                "scenario_schema",
                str(item.path),
                str(item.message),
                preview=blocking,
                generation=blocking,
            )
        )

    document = definition.get("document", {}) or {}
    sources = definition.get("sources", {}) or {}
    template_exists = bool(report.get("template_exists"))
    valid_docx = report.get("valid_docx")

    if not str(definition.get("code") or "").strip():
        issues.append(_issue("error", "missing_code", "code", "Код сценарію не визначено.", preview=True, generation=True))
    if not str(document.get("title") or "").strip():
        issues.append(_issue("error", "missing_title", "document.title", "Назва документа не визначена.", preview=True, generation=True))
    if not str(document.get("template") or "").strip():
        issues.append(_issue("error", "missing_template", "document.template", "DOCX-шаблон не вибрано.", preview=True, generation=True))
    elif not template_exists:
        level = "warning" if mode == "draft" else "error"
        issues.append(_issue(level, "template_not_found", "document.template", "DOCX-шаблон не знайдено у файловому сховищі.", preview=True, generation=True))
    elif valid_docx is False:
        issues.append(_issue("error", "invalid_docx", "document.template", "Файл шаблону не є коректним DOCX.", preview=True, generation=True))

    allowed_sources = sources.get("allowed", []) or []
    if not isinstance(allowed_sources, list) or not allowed_sources:
        issues.append(_issue("error", "missing_sources", "sources.allowed", "Не визначено жодного джерела даних.", preview=True, generation=True))

    # Groups and fields.
    group_keys: list[str] = []
    field_keys: list[str] = []
    field_markers: list[str] = []
    known_field_paths: set[str] = set()
    for group_index, group in _iter_groups(definition):
        group_key = str(group.get("key") or "").strip()
        if not group_key:
            issues.append(_issue("error", "missing_group_key", f"groups[{group_index}].key", "Група не має key.", preview=True, generation=True))
        else:
            group_keys.append(group_key)
        if not str(group.get("title") or "").strip():
            issues.append(_issue("warning", "missing_group_title", f"groups[{group_index}].title", "Група не має назви."))

        for field_index, field in enumerate(group.get("fields", []) or []):
            if not isinstance(field, Mapping):
                issues.append(_issue("error", "invalid_field", f"groups[{group_index}].fields[{field_index}]", "Поле має некоректну структуру.", preview=True, generation=True))
                continue
            path = f"groups[{group_index}].fields[{field_index}]"
            key = str(field.get("key") or field.get("name") or "").strip()
            if not key:
                issues.append(_issue("error", "missing_field_key", f"{path}.key", "Поле не має key.", preview=True, generation=True))
            else:
                field_keys.append(key)
                known_field_paths.add(key)
            marker = normalize_marker(field.get("marker") or key)
            if marker:
                field_markers.append(marker)
            field_type = str(field.get("type") or "text")
            if field_type not in SUPPORTED_FIELD_TYPES:
                issues.append(_issue("error", "unsupported_field_type", f"{path}.type", f"Непідтримуваний тип поля: {field_type}.", preview=True, generation=True))
            if field_type in {"select", "multiselect"} and not field.get("choices"):
                issues.append(_issue("warning", "missing_choices", f"{path}.choices", "Поле вибору не має choices."))
            if field_type == "repeater" and not field.get("fields"):
                issues.append(_issue("error", "empty_repeater", f"{path}.fields", "Repeater не має вкладених полів.", preview=True, generation=True))

    for key, count in Counter(group_keys).items():
        if count > 1:
            issues.append(_issue("error", "duplicate_group_key", "groups", f"Дубльований key групи: {key}.", preview=True, generation=True))
    for key, count in Counter(field_keys).items():
        if count > 1:
            issues.append(_issue("error", "duplicate_field_key", "groups", f"Дубльований key поля: {key}.", preview=True, generation=True))
    for marker, count in Counter(field_markers).items():
        if count > 1:
            issues.append(_issue("warning", "duplicate_field_marker", "groups", f"Кілька полів використовують маркер {marker}.", marker=marker))

    # Raw scalar mapping diagnostics.
    mapping_rows = _mapping_rows(definition)
    for marker, count in Counter(marker for marker, _ in mapping_rows).items():
        if count > 1:
            issues.append(_issue("error", "duplicate_mapping", f"render.scalars.{marker}", "Маркер має більше одного scalar mapping.", marker=marker, preview=True, generation=True))

    for marker, payload in mapping_rows:
        if isinstance(payload, Mapping):
            status = str(payload.get("status") or "mapped")
            source = str(payload.get("source") or "unknown")
            field_name = str(payload.get("field") or payload.get("path") or "").strip()
            required = bool(payload.get("required"))
        else:
            status, source, field_name, required = "mapped", "unknown", str(payload or "").strip(), False
        path = f"render.scalars.{marker}"
        if status not in {"mapped", "manual", "computed", "unmapped", "invalid"}:
            issues.append(_issue("error", "invalid_mapping_status", path, f"Некоректний статус mapping: {status}.", marker=marker, preview=True, generation=True))
        if status == "manual" and source not in {"manual", "unknown", ""}:
            issues.append(_issue("warning", "manual_source_conflict", path, "Manual mapping має несумісне джерело.", marker=marker))
        if status == "computed" and source not in {"computed", "unknown", ""}:
            issues.append(_issue("warning", "computed_source_conflict", path, "Computed mapping має несумісне джерело.", marker=marker))
        if status == "mapped" and not field_name:
            issues.append(_issue("error" if mode != "draft" else "warning", "empty_mapping_field", path, "Mapped-маркер не має field/path.", marker=marker, preview=True, generation=True))
        if required and status in {"unmapped", "invalid"}:
            issues.append(_issue("error" if mode != "draft" else "warning", "required_mapping_unresolved", path, "Обов'язковий mapping не завершено.", marker=marker, preview=True, generation=True))

    # Mapping Plan is the normalized source of marker readiness.
    for entry in plan.get("entries", []) or []:
        marker = normalize_marker(entry.get("marker"))
        status = str(entry.get("status") or "unmapped")
        required = bool(entry.get("required"))
        path = f"render.scalars.{marker}"
        if status in {"unmapped", "invalid"}:
            if mode == "draft":
                level = "warning"
            elif mode == "preview" and not required:
                level = "warning"
            else:
                level = "error"
            issues.append(_issue(level, "unresolved_marker", path, "DOCX-маркер не має завершеного mapping.", marker=marker, preview=required or status == "invalid", generation=True))
        if status == "mapped" and str(entry.get("source") or "unknown") == "unknown":
            issues.append(_issue("warning", "unknown_mapping_source", path, "Для mapping не визначено канонічне джерело SLS.", marker=marker))

    for item in plan.get("issues", []) or []:
        code = str(item.get("code") or "mapping_issue")
        marker = normalize_marker(item.get("marker"))
        path = str(item.get("path") or (f"render.scalars.{marker}" if marker else "render"))
        message = str(item.get("message") or "Помилка Mapping Engine.")
        if code == "dead_mapping":
            issues.append(_issue("warning", code, path, message, marker=marker))
        elif code == "duplicate_docx_marker":
            issues.append(_issue("warning", code, path, message, marker=marker))
        elif code not in {"unmapped_marker", "unknown_source"}:
            issues.append(_issue(str(item.get("level") or "warning"), code, path, message, marker=marker))

    duplicate_mappings = report.get("duplicate_mappings", []) or []
    for item in duplicate_mappings:
        marker = normalize_marker(item.get("marker") if isinstance(item, Mapping) else item)
        issues.append(_issue("error", "duplicate_mapping", f"render.scalars.{marker}", "Маркер має дубльовані mappings.", marker=marker, preview=True, generation=True))

    issues = _deduplicate(issues)
    errors = [item for item in issues if item.level == "error"]
    warnings = [item for item in issues if item.level == "warning"]
    infos = [item for item in issues if item.level == "info"]
    preview_blockers = [item for item in issues if item.blocking_preview and item.level == "error"]
    generation_blockers = [item for item in issues if item.blocking_generation and item.level == "error"]

    status_counts = Counter(str(entry.get("status") or "unmapped") for entry in plan.get("entries", []) or [])
    summary = {
        "errors": len(errors),
        "warnings": len(warnings),
        "info": len(infos),
        "total_issues": len(issues),
        "docx_markers": len(markers),
        "mapped": status_counts.get("mapped", 0),
        "manual": status_counts.get("manual", 0),
        "computed": status_counts.get("computed", 0),
        "unmapped": status_counts.get("unmapped", 0),
        "invalid": status_counts.get("invalid", 0),
        "dead_mappings": sum(1 for item in issues if item.code == "dead_mapping"),
        "duplicate_mappings": sum(1 for item in issues if item.code == "duplicate_mapping"),
        "preview_blockers": len(preview_blockers),
        "generation_blockers": len(generation_blockers),
    }

    return {
        "valid": not errors,
        "mode": mode,
        "ready_for_preview": not preview_blockers,
        "ready_for_generation": not generation_blockers and not errors,
        "errors": [item.to_dict() for item in errors],
        "warnings": [item.to_dict() for item in warnings],
        "info": [item.to_dict() for item in infos],
        "issues": [item.to_dict() for item in issues],
        "summary": summary,
        "mapping_plan": plan,
    }
