"""Platform-wide diagnostics for SLS Document Platform.

Sprint 5.5B Stage 2.5.

The diagnostics module scans every available scenario and aggregates readiness,
template, marker, mapping and validation status without mutating definitions.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .readiness_gate import build_readiness_report
from .scenario_engine import get_scenarios
from .scenario_repository import scenario_repository


def diagnose_scenario(code: str, definition: dict[str, Any]) -> dict[str, Any]:
    """Return a compact diagnostics record for one scenario."""
    marker_report = scenario_repository.marker_report(definition)
    readiness = build_readiness_report(definition, marker_report)
    document = definition.get("document", {}) or {}
    mapping_summary = (readiness.get("mapping_plan") or {}).get("summary", {}) or {}
    validation_summary = (readiness.get("validation") or {}).get("summary", {}) or {}

    return {
        "code": code,
        "title": str(document.get("title") or definition.get("title") or code),
        "category": str(document.get("category") or ""),
        "status": str(document.get("status") or ""),
        "template": str(document.get("template") or ""),
        "template_exists": bool(marker_report.get("template_exists")),
        "valid_docx": bool(
            marker_report.get("valid_docx")
            if marker_report.get("valid_docx") is not None
            else marker_report.get("template_exists")
        ),
        "markers": len(marker_report.get("docx_markers") or marker_report.get("markers") or []),
        "unmapped": int(mapping_summary.get("unmapped", 0) or 0),
        "invalid": int(mapping_summary.get("invalid", 0) or 0),
        "dead_mappings": int(mapping_summary.get("dead_mappings", 0) or 0),
        "errors": int(validation_summary.get("errors", 0) or 0),
        "warnings": int(validation_summary.get("warnings", 0) or 0),
        "ready_for_preview": bool(readiness.get("ready_for_preview")),
        "ready_for_generation": bool(readiness.get("ready_for_generation")),
        "ready_for_5_5c": bool(readiness.get("ready_for_5_5c")),
        "blocking": readiness.get("blocking", []),
    }


def build_platform_diagnostics() -> dict[str, Any]:
    """Scan all loaded scenarios and return a stable acceptance report."""
    scenarios = get_scenarios()
    items: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []

    for code, definition in sorted(scenarios.items()):
        try:
            items.append(diagnose_scenario(code, definition))
        except Exception as exc:
            failures.append({"code": code, "message": str(exc)})

    total = len(items)
    ready = sum(1 for item in items if item["ready_for_5_5c"])
    generation_ready = sum(1 for item in items if item["ready_for_generation"])
    preview_ready = sum(1 for item in items if item["ready_for_preview"])
    missing_templates = sum(1 for item in items if not item["template_exists"])
    invalid_docx = sum(1 for item in items if item["template_exists"] and not item["valid_docx"])
    scenarios_with_errors = sum(1 for item in items if item["errors"] > 0)
    scenarios_with_unmapped = sum(1 for item in items if item["unmapped"] > 0 or item["invalid"] > 0)

    platform_ready = (
        not failures
        and total > 0
        and ready == total
        and missing_templates == 0
        and invalid_docx == 0
        and scenarios_with_errors == 0
        and scenarios_with_unmapped == 0
    )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "platform_ready_for_5_5c": platform_ready,
        "summary": {
            "total_scenarios": total,
            "ready_for_5_5c": ready,
            "ready_for_generation": generation_ready,
            "ready_for_preview": preview_ready,
            "missing_templates": missing_templates,
            "invalid_docx": invalid_docx,
            "scenarios_with_errors": scenarios_with_errors,
            "scenarios_with_unmapped": scenarios_with_unmapped,
            "diagnostic_failures": len(failures),
        },
        "scenarios": items,
        "failures": failures,
    }
