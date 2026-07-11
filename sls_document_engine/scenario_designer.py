"""Scenario definition builder and backward-compatible Designer facade.

Persistence was moved to scenario_repository in Sprint 5.5B Stage 2.1.
Existing imports remain valid to avoid a disruptive migration.
"""
from __future__ import annotations

import copy
import json
from typing import Any, Mapping

from .scenario_engine import ScenarioError
from .docx_marker_service import MARKER_RE, scan_docx_markers
from .scenario_repository import (
    delete_definition,
    definition_marker_report,
    designer_manifest,
    duplicate_definition,
    find_scenario_path,
    history_root,
    list_designer_versions,
    load_for_designer,
    locate_template,
    normalize_code,
    restore_designer_version,
    save_definition,
    save_uploaded_template,
    scenario_file,
    scenario_root,
    template_root,
)

def build_definition(post: Mapping[str, Any], base: Mapping[str, Any] | None = None) -> dict[str, Any]:
    base_data = copy.deepcopy(dict(base or {}))
    for runtime_key in ("metadata", "definition", "title", "description", "category", "template", "output_title", "source_types"):
        base_data.pop(runtime_key, None)

    code = normalize_code(str(post.get("code", "")))
    title = str(post.get("title", "")).strip()
    template = str(post.get("template", "")).strip().replace("\\", "/")
    if not title:
        raise ScenarioError("Назва документа обов'язкова")
    if not template:
        raise ScenarioError("DOCX-шаблон обов'язковий")

    groups = _json_list(str(post.get("groups_json", "[]")), "Групи й поля")
    computed = _json_list(str(post.get("computed_json", "[]")), "Обчислювані значення")
    scalars = _json_object(str(post.get("scalars_json", "{}")), "Scalar mappings")
    blocks = _json_list(str(post.get("blocks_json", "[]")), "Block mappings")
    validation_rules = _json_list(str(post.get("validation_json", "[]")), "Правила валідації")

    allowed_sources = list(post.getlist("sources_allowed")) if hasattr(post, "getlist") else list(post.get("sources_allowed", []))
    priority_sources = [v.strip() for v in str(post.get("sources_priority", "")).split(",") if v.strip()]
    if not allowed_sources:
        allowed_sources = ["case", "contract", "client", "service"]
    if not priority_sources:
        priority_sources = [*allowed_sources, "manual"]

    definition = base_data
    definition.update({
        "code": code,
        "schema": "1.0",
        "document": {
            **dict(base_data.get("document", {})),
            "id": str(post.get("document_id") or code).strip(),
            "title": title,
            "category": str(post.get("category", "Інше")).strip() or "Інше",
            "description": str(post.get("description", "")).strip(),
            "version": str(post.get("version", "1.0")).strip() or "1.0",
            "template": template,
            "output_title": str(post.get("output_title", title)).strip() or title,
            "language": str(post.get("language", "uk")).strip() or "uk",
            "jurisdiction": str(post.get("jurisdiction", "UA")).strip() or "UA",
            "status": str(post.get("status", "active")).strip() or "active",
            "author": str(post.get("author", "Адвокатське бюро Юрія Станька")).strip(),
            "tags": [v.strip() for v in str(post.get("tags", "")).split(",") if v.strip()],
        },
        "sources": {
            "allowed": allowed_sources,
            "required": str(post.get("sources_required", "")) == "on",
            "priority": priority_sources,
            "allow_manual": str(post.get("allow_manual", "")) == "on",
        },
        "groups": groups,
        "render": {
            **dict(base_data.get("render", {})),
            "computed": computed,
            "scalars": scalars,
            "blocks": blocks,
            "conditionals": list(base_data.get("render", {}).get("conditionals", [])),
        },
        "validation": {"rules": validation_rules},
        "ui": {
            **dict(base_data.get("ui", {})),
            "menu_title": str(post.get("menu_title", title)).strip() or title,
            "submit_label": str(post.get("submit_label", "Згенерувати фінальний DOCX")).strip(),
            "show_metadata": str(post.get("show_metadata", "")) == "on",
            "show_source_summary": str(post.get("show_source_summary", "")) == "on",
        },
        "output": {
            "formats": [v for v in ("docx", "pdf") if str(post.get(f"format_{v}", "")) == "on"] or ["docx"],
            "primary": str(post.get("primary_format", "docx")),
            "auto_pdf": str(post.get("auto_pdf", "")) == "on",
            "viewer": str(post.get("viewer", "")) == "on",
            "print": str(post.get("print", "")) == "on",
            "download_docx": str(post.get("download_docx", "")) == "on",
            "download_pdf": str(post.get("download_pdf", "")) == "on",
            "open_after_generate": str(post.get("open_after_generate", "")) == "on",
        },
        "storage": {
            **dict(base_data.get("storage", {})),
            "strategy": str(post.get("storage_strategy", "source_generated_documents")),
            "folder_name": str(post.get("folder_name", "13_Згенеровані документи")),
            "service_subfolder": str(post.get("service_subfolder", "Складений документ/13_Згенеровані документи")),
            "client_subfolder": str(post.get("client_subfolder", "Документи клієнта/13_Згенеровані документи")),
            "fallback_folder": str(post.get("fallback_folder", "generated_documents")),
            "preview_subfolder": str(post.get("preview_subfolder", "_preview")),
            "overwrite": str(post.get("overwrite", "")) == "on",
        },
        "workflow": {
            "actions": list(post.getlist("workflow_actions")) if hasattr(post, "getlist") else ["preview", "save_docx"],
            "default_action": str(post.get("default_action", "save_docx")),
            "require_validation": str(post.get("require_validation", "")) == "on",
            "confirm_before_save": str(post.get("confirm_before_save", "")) == "on",
            "archive_after_save": str(post.get("archive_after_save", "")) == "on",
        },
        "permissions": copy.deepcopy(base_data.get("permissions", {"roles": [], "actions": {}, "deny_by_default": False})),
        "history": {
            **dict(base_data.get("history", {})),
            "enabled": str(post.get("history_enabled", "")) == "on",
            "save_versions": str(post.get("save_versions", "")) == "on",
            "audit": str(post.get("audit", "")) == "on",
            "retain": int(str(post.get("retain", "0") or "0")),
        },
        "ai": copy.deepcopy(base_data.get("ai", {
            "enabled": False, "summary": False, "suggestions": False,
            "required_documents_check": False, "legal_review": False, "risk_check": False,
        })),
    })
    return definition

__all__ = [
    "ScenarioError", "build_definition", "delete_definition",
    "definition_marker_report", "designer_manifest", "duplicate_definition",
    "find_scenario_path", "history_root", "list_designer_versions",
    "load_for_designer", "locate_template", "normalize_code",
    "restore_designer_version", "save_definition", "save_uploaded_template",
    "scan_docx_markers", "scenario_file", "scenario_root", "template_root",
]
