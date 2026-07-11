"""Integration readiness gate for SLS Document Platform.

Sprint 5.5B Stage 2.4.

The gate aggregates the already existing validation, marker, mapping and
preview-context contracts. It does not mutate scenario definitions and does not
generate final documents.
"""
from __future__ import annotations

from typing import Any, Mapping

from .enterprise_validation import validate_enterprise_scenario
from .mapping_engine import mapping_plan_json
from .preview_context import build_preview_context


def _check(
    code: str,
    title: str,
    passed: bool,
    *,
    level: str = "error",
    detail: str = "",
) -> dict[str, Any]:
    return {
        "code": code,
        "title": title,
        "passed": bool(passed),
        "level": level,
        "detail": detail,
    }


def build_readiness_report(
    definition: Mapping[str, Any],
    marker_report: Mapping[str, Any],
    *,
    object_type: str = "",
    source_obj: Any = None,
    manual_data: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a stable readiness report for transition to Document Engine."""
    markers = (
        marker_report.get("docx_markers")
        or marker_report.get("markers")
        or []
    )
    mapping_plan = mapping_plan_json(
        markers,
        definition,
        include_suggestions=True,
    )
    validation = validate_enterprise_scenario(
        definition,
        marker_report,
        mode="generation",
    )

    preview = None
    if object_type and source_obj is not None:
        preview = build_preview_context(
            definition,
            marker_report,
            object_type=object_type,
            source_obj=source_obj,
            manual_data=manual_data or {},
        )

    document = definition.get("document", {}) or {}
    template_exists = bool(marker_report.get("template_exists"))
    valid_docx = marker_report.get("valid_docx")
    if valid_docx is None:
        # Backward compatibility with Stage 2.1 reports.
        valid_docx = template_exists

    mapping_summary = mapping_plan.get("summary", {}) or {}
    validation_summary = validation.get("summary", {}) or {}

    checks = [
        _check(
            "scenario_code",
            "Стабільний код сценарію",
            bool(definition.get("code")),
            detail=str(definition.get("code") or "Код відсутній"),
        ),
        _check(
            "document_title",
            "Назва документа",
            bool(document.get("title")),
            detail=str(document.get("title") or "Назва відсутня"),
        ),
        _check(
            "template_exists",
            "DOCX-шаблон знайдено",
            template_exists,
            detail=str(marker_report.get("template_path") or "Шлях не визначено"),
        ),
        _check(
            "valid_docx",
            "DOCX-шаблон читається",
            bool(valid_docx),
            detail="Файл успішно проаналізовано" if valid_docx else "DOCX не пройшов аналіз",
        ),
        _check(
            "markers_present",
            "У шаблоні є маркери",
            len(markers) > 0,
            level="warning",
            detail=f"Унікальних маркерів: {len(markers)}",
        ),
        _check(
            "mapping_complete",
            "Усі маркери зіставлені",
            int(mapping_summary.get("unmapped", 0) or 0) == 0
            and int(mapping_summary.get("invalid", 0) or 0) == 0,
            detail=(
                f"unmapped: {mapping_summary.get('unmapped', 0)}, "
                f"invalid: {mapping_summary.get('invalid', 0)}"
            ),
        ),
        _check(
            "no_dead_mappings",
            "Немає зайвих mapping",
            int(mapping_summary.get("dead_mappings", 0) or 0) == 0,
            level="warning",
            detail=f"dead mappings: {mapping_summary.get('dead_mappings', 0)}",
        ),
        _check(
            "enterprise_validation",
            "Enterprise Validation пройдена",
            bool(validation.get("valid")),
            detail=(
                f"errors: {validation_summary.get('errors', 0)}, "
                f"warnings: {validation_summary.get('warnings', 0)}"
            ),
        ),
    ]

    if preview is not None:
        preview_summary = preview.get("summary", {}) or {}
        checks.extend([
            _check(
                "preview_context",
                "Preview Context побудовано",
                True,
                detail=str(preview.get("source_label") or "Джерело вибрано"),
            ),
            _check(
                "preview_resolved",
                "Усі Preview-значення resolved",
                int(preview_summary.get("unresolved", 0) or 0) == 0,
                detail=(
                    f"resolved: {preview_summary.get('resolved', 0)}, "
                    f"unresolved: {preview_summary.get('unresolved', 0)}"
                ),
            ),
        ])
    else:
        checks.append(
            _check(
                "preview_source",
                "Тестове джерело для Preview",
                False,
                level="warning",
                detail="Для повного readiness-report оберіть реальне джерело SLS.",
            )
        )

    blocking = [
        item
        for item in checks
        if not item["passed"] and item["level"] == "error"
    ]
    warnings = [
        item
        for item in checks
        if not item["passed"] and item["level"] == "warning"
    ]

    ready_for_5_5c = (
        not blocking
        and bool(validation.get("ready_for_generation"))
        and (preview is None or bool(preview.get("ready_for_preview")))
    )

    return {
        "scenario": str(definition.get("code") or ""),
        "ready_for_5_5c": ready_for_5_5c,
        "ready_for_generation": bool(validation.get("ready_for_generation")),
        "ready_for_preview": (
            bool(preview.get("ready_for_preview"))
            if preview is not None
            else bool(validation.get("ready_for_preview"))
        ),
        "checks": checks,
        "blocking": blocking,
        "warnings": warnings,
        "summary": {
            "total": len(checks),
            "passed": sum(1 for item in checks if item["passed"]),
            "failed": sum(1 for item in checks if not item["passed"]),
            "blocking": len(blocking),
            "warnings": len(warnings),
        },
        "validation": validation,
        "mapping_plan": mapping_plan,
        "marker_report": dict(marker_report),
        "preview": preview,
    }
