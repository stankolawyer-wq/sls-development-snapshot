from __future__ import annotations

import re
from collections import OrderedDict
from typing import Any


def safe_code(value: str) -> str:
    value = re.sub(r"[^a-z0-9._-]+", "_", str(value or "").lower().strip())
    value = re.sub(r"_+", "_", value).strip("._-")
    return value or "document.scenario"


def smart_form(variables: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()

    for item in variables:
        marker = str(item.get("marker") or "").strip()
        if not marker:
            continue

        source_type = str(item.get("source_type") or "manual")
        source_path = str(item.get("source_path") or "").strip()
        autofill = [source_path] if source_type == "sls" and source_path else []

        field = {
            # Dotted keys are canonical in the frozen Document Platform.
            "key": marker,
            "name": marker,
            "marker": "{{" + marker + "}}",
            "label": str(item.get("label") or marker),
            "type": str(item.get("field_type") or "text"),
            "required": bool(item.get("required")),
            "editable": source_type != "computed",
            "show_in_workspace": True,
            "autofill": autofill,
            "validation": {},
            "visible_if": "",
            "readonly_when_autofilled": False,
            "help_text": str(item.get("rationale") or ""),
            "ai_confidence": float(item.get("confidence") or 0),
            "ai_source_type": source_type,
        }
        groups.setdefault(
            str(item.get("group") or "Дані документа"),
            [],
        ).append(field)

    return [
        {
            "key": f"group_{index}",
            "title": title,
            "description": "",
            "visible_if": "",
            "fields": fields,
        }
        for index, (title, fields) in enumerate(groups.items(), start=1)
    ]


def scenario(
    code: str,
    title: str,
    category: str,
    analysis: dict[str, Any],
    groups: list[dict[str, Any]],
) -> dict[str, Any]:
    code = safe_code(code)
    scalars: dict[str, Any] = {}
    blocks: list[dict[str, Any]] = []

    for item in analysis.get("variables") or []:
        marker = str(item.get("marker") or "").strip()
        if not marker:
            continue

        source_type = str(item.get("source_type") or "manual")
        source_path = str(item.get("source_path") or "").strip()
        source = source_path if source_type == "sls" and source_path else marker
        marker_token = "{{" + marker + "}}"

        if item.get("field_type") in {"textarea", "richtext", "attachments"}:
            blocks.append({
                "marker": marker_token,
                "source": source,
                "transform": (
                    "attachments"
                    if item.get("field_type") == "attachments"
                    else "lines"
                ),
            })
        else:
            scalars[marker_token] = {
                "field": source,
                "required": bool(item.get("required")),
            }

    document_info = analysis.get("document") or {}
    return {
        "code": code,
        "schema": "1.0",
        "document": {
            "id": code,
            "title": title,
            "category": category or "legal",
            "description": str(document_info.get("summary") or ""),
            "version": "1.0",
            "template": f"{code}/template.docx",
            "output_title": title,
            "language": str(document_info.get("language") or "uk"),
            "jurisdiction": str(document_info.get("jurisdiction") or "ukraine"),
            "status": "draft",
            "author": "Адвокатське бюро Юрія Станька",
            "tags": ["ai-document-intelligence"],
            "active": False,
        },
        "sources": {
            "allowed": ["case", "client", "contract", "service"],
            "required": False,
            "priority": ["case", "client", "contract", "service", "manual"],
            "allow_manual": True,
        },
        "groups": groups,
        "render": {
            "computed": [],
            "scalars": scalars,
            "blocks": blocks,
            "conditionals": [],
        },
        "validation": {"rules": []},
        "ui": {
            "menu_title": title,
            "submit_label": "Згенерувати фінальний DOCX",
            "show_metadata": False,
            "show_source_summary": True,
            "layout": "sections",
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
            "filename": title,
        },
        "storage": {
            "strategy": "source_generated_documents",
            "folder_name": "13_Згенеровані документи",
            "fallback_folder": "generated_documents",
            "preview_subfolder": "_preview",
            "overwrite": False,
            "versioning": True,
        },
        "workflow": {
            "actions": ["preview", "save_docx"],
            "default_action": "save_docx",
            "require_validation": True,
            "confirm_before_save": False,
            "preview": True,
            "generate": True,
            "open_viewer": True,
            "save_to_source": True,
            "create_version": True,
        },
        "permissions": {
            "roles": [],
            "actions": {},
            "deny_by_default": False,
        },
        "history": {
            "enabled": True,
            "save_versions": True,
            "audit": True,
            "retain": 0,
            "keep_versions": True,
        },
        "ai": {
            "enabled": True,
            "generated": True,
            "provider": (analysis.get("_provider") or {}).get("provider"),
            "model": (analysis.get("_provider") or {}).get("model"),
        },
    }


def quality(
    analysis: dict[str, Any],
    injection: dict[str, Any] | None = None,
) -> dict[str, Any]:
    variables = analysis.get("variables") or []
    low = [
        item for item in variables
        if float(item.get("confidence") or 0) < 0.80
    ]
    blocking: list[str] = []
    warnings = list(analysis.get("warnings") or [])

    if not variables:
        blocking.append(
            "Не визначено жодного змінного поля. Draft scenario створювати не можна."
        )
    if injection and injection.get("skipped_count"):
        blocking.append(
            f"Не вставлено markers: {injection['skipped_count']}."
        )

    if not variables:
        score = 0.0
    else:
        score = 100.0
        score -= min(40.0, len(low) * 5.0)
        score -= min(40.0, len(blocking) * 20.0)
        score -= min(15.0, len(warnings) * 2.0)
        score = max(0.0, round(score, 1))

    mapped = sum(
        1 for item in variables
        if item.get("source_type") == "sls"
    )
    return {
        "score": score,
        "total_variables": len(variables),
        "mapped_variables": mapped,
        "manual_variables": len(variables) - mapped,
        "low_confidence": len(low),
        "blocking_issues": blocking,
        "warnings": warnings,
        "ready_for_draft": bool(variables) and not blocking,
        "ready_for_activation": (
            bool(variables)
            and not blocking
            and not low
            and score >= 85
        ),
    }
