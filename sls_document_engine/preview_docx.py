"""Temporary DOCX Preview service for SLS Enterprise Wizard.

Sprint 5.5B Stage 2.3D.

The service delegates rendering to the existing canonical SLS DOCX engine.
Preview files are written through the scenario's preview storage strategy and
are not treated as final generated documents.
"""
from __future__ import annotations

from typing import Any, Mapping

from .context_provider import render_docx
from .services import document_viewer_urls


class PreviewDocxError(ValueError):
    """Raised when a DOCX preview cannot be safely generated."""


def _render_data(preview: Mapping[str, Any], manual_data: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Build a renderer-friendly flat payload from Preview Context rows."""
    data: dict[str, Any] = {}
    manual_data = dict(manual_data or {})

    context = preview.get("context") or {}
    if isinstance(context, Mapping):
        # Preserve flat legacy/canonical values where present.
        for key, value in context.items():
            if isinstance(key, str) and not key.startswith("_") and not isinstance(value, Mapping):
                data[key] = value

    for row in preview.get("markers", []) or []:
        if not isinstance(row, Mapping):
            continue
        marker = str(row.get("marker") or "").strip()
        field_path = str(row.get("field") or "").strip()
        value = row.get("value")

        if not row.get("resolved"):
            continue
        if marker:
            data[marker] = value
        if field_path:
            data[field_path] = value

    # Manual values have the highest priority.
    for key, value in manual_data.items():
        key = str(key or "").strip()
        if key:
            data[key] = value

    return data


def generate_preview_docx(
    scenario_code: str,
    preview: Mapping[str, Any],
    *,
    object_type: str,
    source_obj: Any,
    manual_data: Mapping[str, Any] | None = None,
    return_url: str = "",
) -> dict[str, Any]:
    """Generate a temporary preview using the canonical DOCX renderer."""
    if not scenario_code:
        raise PreviewDocxError(
            "Для DOCX Preview сценарій потрібно спочатку зберегти як чернетку."
        )
    if source_obj is None or not object_type:
        raise PreviewDocxError("Для DOCX Preview потрібно обрати джерело SLS.")
    if not preview.get("ready_for_preview"):
        unresolved = preview.get("unresolved_markers") or []
        suffix = f": {', '.join(map(str, unresolved[:10]))}" if unresolved else ""
        raise PreviewDocxError(
            "DOCX Preview заблоковано: залишилися unresolved маркери" + suffix
        )

    data = _render_data(preview, manual_data)
    path = render_docx(
        scenario_code,
        data,
        object_type,
        source_obj,
        preview=True,
    )
    urls = document_viewer_urls(
        path,
        title=f"Preview · {scenario_code}",
        return_url=return_url,
        source="SLS Enterprise Scenario Wizard",
    )
    return {
        "path": str(path),
        "filename": path.name,
        "viewer_url": urls.get("viewer_url", ""),
        "download_url": urls.get("download_url", ""),
        "print_url": urls.get("print_url", ""),
        "pdf_url": urls.get("pdf_url", ""),
    }
