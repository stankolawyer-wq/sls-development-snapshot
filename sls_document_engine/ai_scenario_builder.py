"""AI scenario builder: plain DOCX -> semantic analysis -> marked DOCX -> scenario."""
from __future__ import annotations

import json
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

from .ai_provider import AIProviderError, provider_status, structured_response
from .docx_semantic_service import extract_segments, inject_markers, segments_for_ai
from .scenario_repository import scenario_repository


CANONICAL_PATHS = [
    "court.name", "court.address", "judge.full_name",
    "case.number", "case.proceeding_number", "case.subject", "case.role",
    "case.claimant_name", "case.respondent_name",
    "client.full_name", "client.address", "client.registered_address",
    "client.birth_date_text", "client.tax_number", "client.phone",
    "client.email", "client.e_court_status",
    "contract.number", "contract.date_text",
    "hearing.date_text", "hearing.time_text",
    "representative.full_name", "representative.address",
    "representative.tax_number", "representative.phone",
    "representative.email", "representative.e_court_status",
    "system.today_text",
]

ANALYSIS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "document_title": {"type": "string"},
        "document_code_suggestion": {"type": "string"},
        "category": {"type": "string"},
        "document_type": {"type": "string"},
        "summary": {"type": "string"},
        "variables": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "segment_id": {"type": "string"},
                    "exact_text": {"type": "string"},
                    "marker": {"type": "string"},
                    "label": {"type": "string"},
                    "group": {"type": "string"},
                    "field_type": {
                        "type": "string",
                        "enum": [
                            "text", "textarea", "date", "datetime", "number",
                            "email", "phone", "address", "boolean", "checkbox",
                            "select", "attachments"
                        ],
                    },
                    "source_type": {
                        "type": "string",
                        "enum": ["sls", "manual", "computed"],
                    },
                    "source_path": {"type": "string"},
                    "required": {"type": "boolean"},
                    "confidence": {"type": "number"},
                    "rationale": {"type": "string"},
                },
                "required": [
                    "segment_id", "exact_text", "marker", "label", "group",
                    "field_type", "source_type", "source_path", "required",
                    "confidence", "rationale"
                ],
                "additionalProperties": False,
            },
        },
        "warnings": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "document_title", "document_code_suggestion", "category",
        "document_type", "summary", "variables", "warnings"
    ],
    "additionalProperties": False,
}

SYSTEM_INSTRUCTIONS = """You are the semantic document-template analyst for a Ukrainian law-firm CRM named SLS.
Analyze an ordinary DOCX represented as ordered text segments. Identify only genuinely variable
fragments that should change between matters. Do not replace stable legal reasoning, statutory text,
headings, punctuation, or stylistic boilerplate.

For each variable:
- segment_id must exactly match an input segment id;
- exact_text must be a verbatim contiguous substring of that segment;
- marker must be stable lowercase dot notation in English;
- use a canonical SLS path when the value can come from CRM;
- use source_type=manual for matter-specific text not stored in SLS;
- use source_type=computed only for deterministic composed text;
- confidence must be between 0 and 1;
- avoid duplicate variables and overlapping replacements;
- prefer canonical paths from the supplied catalog;
- names, court, case numbers, dates, addresses, contacts, roles and hearing details are usually variable;
- long legal arguments are not variables unless clearly factual placeholders;
- never invent personal data.

Return only the strict structured result.
"""


def _safe_code(value: str) -> str:
    value = re.sub(r"[^a-z0-9._-]+", "_", value.strip().lower())
    value = re.sub(r"_+", "_", value).strip("._-")
    return value or "document.scenario"


def analyze_docx(path: str | Path) -> dict[str, Any]:
    _document, segments = extract_segments(path)
    rows = segments_for_ai(segments)
    if not rows:
        raise AIProviderError("DOCX не містить тексту для аналізу.")
    prompt = (
        "CANONICAL SLS FIELD PATHS:\n"
        + "\n".join(f"- {path}" for path in CANONICAL_PATHS)
        + "\n\nDOCUMENT SEGMENTS JSON:\n"
        + json.dumps(rows, ensure_ascii=False)
    )
    analysis, meta = structured_response(
        instructions=SYSTEM_INSTRUCTIONS,
        input_text=prompt,
        schema_name="sls_docx_semantic_analysis",
        schema=ANALYSIS_SCHEMA,
        reasoning_effort="medium",
    )
    valid_ids = {row["id"] for row in rows}
    cleaned: list[dict[str, Any]] = []
    seen_markers: set[str] = set()
    for item in analysis.get("variables") or []:
        marker = _safe_code(str(item.get("marker") or ""))
        exact_text = str(item.get("exact_text") or "")
        segment_id = str(item.get("segment_id") or "")
        if segment_id not in valid_ids or not exact_text or marker in seen_markers:
            continue
        item = dict(item)
        item["marker"] = marker
        item["confidence"] = max(0.0, min(1.0, float(item.get("confidence") or 0)))
        if item.get("source_type") == "sls" and item.get("source_path") not in CANONICAL_PATHS:
            item["source_type"] = "manual"
            item["source_path"] = marker.replace(".", "_")
        cleaned.append(item)
        seen_markers.add(marker)
    analysis["variables"] = cleaned
    analysis["document_code_suggestion"] = _safe_code(
        str(analysis.get("document_code_suggestion") or analysis.get("document_title") or "")
    )
    analysis["_meta"] = meta
    analysis["_provider"] = provider_status().__dict__
    analysis["_segment_count"] = len(rows)
    return analysis


def _field_from_variable(item: dict[str, Any]) -> dict[str, Any]:
    marker = str(item["marker"])
    source_type = str(item.get("source_type") or "manual")
    source_path = str(item.get("source_path") or "")
    field_key = marker.replace(".", "_")
    field = {
        "key": field_key,
        "marker": "{{" + marker + "}}",
        "label": str(item.get("label") or marker),
        "type": str(item.get("field_type") or "text"),
        "required": bool(item.get("required")),
        "editable": True,
        "show_in_workspace": source_type != "computed",
        "help_text": str(item.get("rationale") or ""),
        "ai_confidence": float(item.get("confidence") or 0),
        "ai_source_type": source_type,
    }
    if source_type == "sls" and source_path:
        field["autofill"] = [source_path]
    else:
        field["autofill"] = []
    return field


def _definition(
    *,
    code: str,
    title: str,
    category: str,
    analysis: dict[str, Any],
) -> dict[str, Any]:
    variables = analysis.get("variables") or []
    groups_map: dict[str, list[dict[str, Any]]] = {}
    scalars: dict[str, Any] = {}
    blocks: list[dict[str, Any]] = []

    for item in variables:
        marker = str(item["marker"])
        field = _field_from_variable(item)
        group = str(item.get("group") or "Дані документа")
        groups_map.setdefault(group, []).append(field)
        source = (
            str(item.get("source_path") or "")
            if item.get("source_type") == "sls"
            else field["key"]
        )
        if field["type"] in {"textarea", "attachments"}:
            transform = "lines" if field["type"] == "textarea" else "attachments"
            blocks.append({
                "marker": "{{" + marker + "}}",
                "source": source,
                "transform": transform,
            })
        else:
            scalars["{{" + marker + "}}"] = {
                "field": source,
                "required": bool(field["required"]),
            }

    groups = [
        {
            "key": _safe_code(title_).replace(".", "_"),
            "title": title_,
            "description": "",
            "fields": fields,
        }
        for title_, fields in groups_map.items()
    ]
    return {
        "code": code,
        "schema": "1.0",
        "document": {
            "id": code,
            "title": title,
            "category": category,
            "description": str(analysis.get("summary") or "Створено AI Document Builder."),
            "version": "1.0",
            "template": f"{code}/template.docx",
            "output_title": title,
            "language": "uk",
            "jurisdiction": "UA",
            "status": "draft",
            "author": "Адвокатське бюро Юрія Станька",
            "tags": ["ai-generated"],
        },
        "sources": {
            "allowed": ["case", "client", "contract", "service"],
            "required": False,
            "priority": ["case", "client", "contract", "service", "manual"],
            "allow_manual": True,
        },
        "groups": groups,
        "fields": [
            dict(field, section=group["key"])
            for group in groups for field in group["fields"]
        ],
        "render": {
            "computed": [],
            "scalars": scalars,
            "blocks": blocks,
            "conditionals": [],
        },
        "validation": {"rules": []},
        "ui": {
            "menu_title": title,
            "submit_label": "Згенерувати DOCX",
            "show_source_summary": True,
        },
        "output": {
            "formats": ["docx", "pdf"],
            "primary": "docx",
            "auto_pdf": True,
            "viewer": True,
            "print": True,
            "download_docx": True,
            "download_pdf": True,
            "open_after_generate": True,
        },
        "storage": {
            "strategy": "source_generated_documents",
            "folder_name": "13_Згенеровані документи",
            "preview_subfolder": "_preview",
            "overwrite": False,
        },
        "workflow": {
            "actions": ["preview", "save_docx"],
            "default_action": "save_docx",
            "require_validation": True,
        },
        "permissions": {"roles": [], "actions": {}, "deny_by_default": False},
        "history": {"enabled": True, "save_versions": True, "audit": True, "retain": 0},
        "ai": {
            "enabled": True,
            "generated": True,
            "provider": "openai",
            "model": analysis.get("_meta", {}).get("model"),
            "response_id": analysis.get("_meta", {}).get("response_id"),
            "warnings": analysis.get("warnings") or [],
        },
    }


def create_scenario_from_plain_docx(
    *,
    source_path: str | Path,
    code: str,
    title: str,
    category: str,
    analysis: dict[str, Any],
) -> dict[str, Any]:
    code = _safe_code(code)
    variables = analysis.get("variables") or []
    if not variables:
        raise AIProviderError("AI не визначив жодного змінного фрагмента.")
    with tempfile.TemporaryDirectory(prefix="sls_ai_builder_") as tmp:
        marked_path = Path(tmp) / "template.docx"
        injection = inject_markers(
            source_path=source_path,
            destination_path=marked_path,
            replacements=variables,
        )
        if not injection["applied_count"]:
            raise AIProviderError(
                "Не вдалося вставити жодного маркера: DOCX змінився після аналізу "
                "або AI не повернув точні фрагменти."
            )
        definition = _definition(
            code=code,
            title=title,
            category=category,
            analysis=analysis,
        )
        scenario_repository.save_template_path(marked_path, code, "template.docx")
        scenario_path = scenario_repository.save_draft(definition, old_code=code)
    return {
        "code": code,
        "scenario_path": str(scenario_path),
        "injection": injection,
        "definition": definition,
    }
