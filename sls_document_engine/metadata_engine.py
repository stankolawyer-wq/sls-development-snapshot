"""Enterprise metadata layer for SLS Document Platform.

The module turns a scenario into a complete, normalized document definition.
It is intentionally independent from Django models and from concrete document
kinds. Metadata describes identity, source policy, workflow, outputs, storage,
permissions, history and future AI capabilities.
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

SUPPORTED_SCHEMA_VERSIONS = {"1.0"}
SUPPORTED_OUTPUT_FORMATS = {"docx", "pdf", "html"}
SUPPORTED_WORKFLOW_ACTIONS = {"preview", "save_docx", "download_docx", "download_pdf", "print", "archive"}
SUPPORTED_SOURCE_TYPES = {"case", "contract", "client", "service", "consultation", "manual"}


@dataclass(frozen=True)
class MetadataIssue:
    level: str
    path: str
    message: str


class MetadataError(ValueError):
    pass


def _deep_merge(base: dict, override: Mapping[str, Any]) -> dict:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, Mapping) and isinstance(result.get(key), Mapping):
            result[key] = _deep_merge(dict(result[key]), value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _slug(value: str) -> str:
    value = re.sub(r"[^\w.-]+", "_", str(value or ""), flags=re.UNICODE).strip("_")
    return value or "document"


def default_metadata(code: str, document: Mapping[str, Any] | None = None) -> dict:
    doc = dict(document or {})
    title = str(doc.get("title") or code)
    return {
        "schema": "1.0",
        "document": {
            "id": str(doc.get("id") or code),
            "version": str(doc.get("version") or "1.0"),
            "title": title,
            "subtitle": str(doc.get("subtitle") or ""),
            "category": str(doc.get("category") or "Інше"),
            "description": str(doc.get("description") or ""),
            "template": str(doc.get("template") or ""),
            "output_title": str(doc.get("output_title") or title),
            "language": str(doc.get("language") or "uk"),
            "jurisdiction": str(doc.get("jurisdiction") or "UA"),
            "status": str(doc.get("status") or "active"),
            "author": str(doc.get("author") or "Адвокатське бюро Юрія Станька"),
            "tags": list(doc.get("tags") or []),
        },
        "sources": {
            "allowed": ["case", "contract", "client", "service"],
            "priority": ["case", "contract", "client", "service", "manual"],
            "required": False,
            "allow_manual": True,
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
            "service_subfolder": "Складений документ/13_Згенеровані документи",
            "client_subfolder": "Документи клієнта/13_Згенеровані документи",
            "fallback_folder": "generated_documents",
            "preview_subfolder": "_preview",
            "overwrite": True,
        },
        "workflow": {
            "actions": ["preview", "save_docx"],
            "default_action": "save_docx",
            "require_validation": True,
            "confirm_before_save": False,
            "archive_after_save": False,
        },
        "permissions": {
            "roles": [],
            "actions": {},
            "deny_by_default": False,
        },
        "history": {
            "enabled": False,
            "save_versions": False,
            "audit": True,
            "retain": 0,
        },
        "ai": {
            "enabled": False,
            "summary": False,
            "suggestions": False,
            "required_documents_check": False,
            "legal_review": False,
            "risk_check": False,
        },
        "ui": {
            "menu_title": title,
            "submit_label": "Згенерувати фінальний DOCX",
            "show_metadata": False,
            "show_source_summary": True,
        },
    }


def normalize_metadata(raw: Mapping[str, Any], code: str) -> dict:
    raw_copy = copy.deepcopy(dict(raw))
    document = raw_copy.get("document") or {}
    metadata = default_metadata(code, document)

    # New schema may place platform metadata at root or under `metadata`.
    explicit = raw_copy.get("metadata") or {}
    root_sections = {
        key: raw_copy[key]
        for key in ("schema", "sources", "output", "storage", "workflow", "permissions", "history", "ai", "ui")
        if key in raw_copy
    }
    metadata = _deep_merge(metadata, root_sections)
    metadata = _deep_merge(metadata, explicit)
    metadata["document"] = _deep_merge(metadata["document"], document)

    # Compatibility aliases.
    metadata["schema"] = str(metadata.get("schema") or "1.0")
    metadata["document"]["id"] = str(metadata["document"].get("id") or code)
    metadata["document"]["version"] = str(metadata["document"].get("version") or "1.0")
    metadata["document"]["tags"] = list(metadata["document"].get("tags") or [])

    allowed = metadata["sources"].get("allowed") or []
    metadata["sources"]["allowed"] = list(dict.fromkeys(str(v) for v in allowed))
    priority = metadata["sources"].get("priority") or metadata["sources"]["allowed"]
    metadata["sources"]["priority"] = list(dict.fromkeys(str(v) for v in priority))

    formats = metadata["output"].get("formats") or ["docx"]
    metadata["output"]["formats"] = list(dict.fromkeys(str(v).lower() for v in formats))
    if metadata["output"].get("primary") not in metadata["output"]["formats"]:
        metadata["output"]["primary"] = metadata["output"]["formats"][0]

    actions = metadata["workflow"].get("actions") or ["save_docx"]
    metadata["workflow"]["actions"] = list(dict.fromkeys(str(v) for v in actions))
    if metadata["workflow"].get("default_action") not in metadata["workflow"]["actions"]:
        metadata["workflow"]["default_action"] = metadata["workflow"]["actions"][0]

    metadata["permissions"]["roles"] = list(metadata["permissions"].get("roles") or [])
    metadata["permissions"]["actions"] = dict(metadata["permissions"].get("actions") or {})
    metadata["ui"]["menu_title"] = metadata["ui"].get("menu_title") or metadata["document"]["title"]
    metadata["ui"]["submit_label"] = metadata["ui"].get("submit_label") or "Згенерувати фінальний DOCX"
    return metadata


def validate_metadata(metadata: Mapping[str, Any]) -> list[MetadataIssue]:
    issues: list[MetadataIssue] = []
    schema = str(metadata.get("schema") or "")
    if schema not in SUPPORTED_SCHEMA_VERSIONS:
        issues.append(MetadataIssue("error", "schema", f"Непідтримувана версія metadata schema: {schema}"))

    document = metadata.get("document") or {}
    for key in ("id", "version", "title", "template"):
        if not document.get(key):
            issues.append(MetadataIssue("error", f"document.{key}", "Обов'язкове значення відсутнє"))

    allowed = metadata.get("sources", {}).get("allowed") or []
    if not allowed:
        issues.append(MetadataIssue("error", "sources.allowed", "Потрібно визначити хоча б одне джерело"))
    for source in allowed:
        if source not in SUPPORTED_SOURCE_TYPES:
            issues.append(MetadataIssue("warning", "sources.allowed", f"Невідомий тип джерела: {source}"))

    formats = metadata.get("output", {}).get("formats") or []
    for fmt in formats:
        if fmt not in SUPPORTED_OUTPUT_FORMATS:
            issues.append(MetadataIssue("error", "output.formats", f"Непідтримуваний формат: {fmt}"))

    for action in metadata.get("workflow", {}).get("actions") or []:
        if action not in SUPPORTED_WORKFLOW_ACTIONS:
            issues.append(MetadataIssue("warning", "workflow.actions", f"Невідомий workflow action: {action}"))

    storage = metadata.get("storage", {})
    for key in ("folder_name", "fallback_folder", "preview_subfolder"):
        value = str(storage.get(key) or "")
        if value and (".." in Path(value).parts or Path(value).is_absolute()):
            issues.append(MetadataIssue("error", f"storage.{key}", "Шлях має бути відносним і без '..'"))
    return issues


def action_enabled(metadata: Mapping[str, Any], action: str) -> bool:
    return action in (metadata.get("workflow", {}).get("actions") or [])


def output_enabled(metadata: Mapping[str, Any], key: str, default: bool = False) -> bool:
    return bool(metadata.get("output", {}).get(key, default))


def user_roles(user: Any) -> set[str]:
    if not getattr(user, "is_authenticated", False):
        return set()
    roles = set()
    if getattr(user, "is_superuser", False):
        roles.update({"admin", "lawyer", "assistant"})
    if getattr(user, "is_staff", False):
        roles.add("admin")
    try:
        roles.update(str(name).strip().lower() for name in user.groups.values_list("name", flat=True))
    except Exception:
        pass
    return roles


def user_can(metadata: Mapping[str, Any], user: Any, action: str = "generate") -> bool:
    permissions = metadata.get("permissions", {}) or {}
    action_roles = permissions.get("actions", {}).get(action)
    required = list(action_roles if action_roles is not None else permissions.get("roles") or [])
    if not required:
        return not bool(permissions.get("deny_by_default", False))
    return bool(user_roles(user).intersection(str(r).lower() for r in required))


def _value_at(data: Mapping[str, Any], path: str, default: Any = "") -> Any:
    if path in data:
        return data[path]
    current: Any = data
    for part in path.split("."):
        if isinstance(current, Mapping):
            current = current.get(part, default)
        else:
            current = getattr(current, part, default)
        if current is default:
            break
    return current


def render_output_title(metadata: Mapping[str, Any], data: Mapping[str, Any]) -> str:
    pattern = str(metadata.get("document", {}).get("output_title") or metadata.get("document", {}).get("title") or "document")

    def replace(match):
        value = _value_at(data, match.group(1), "")
        return "" if value is None else str(value)

    title = re.sub(r"\{([\w.]+)\}", replace, pattern)
    return title.strip() or str(metadata.get("document", {}).get("title") or "document")


def storage_subfolder(metadata: Mapping[str, Any], object_type: str) -> Path:
    storage = metadata.get("storage", {}) or {}
    if object_type == "service":
        value = storage.get("service_subfolder") or storage.get("folder_name") or "13_Згенеровані документи"
    elif object_type == "client":
        value = storage.get("client_subfolder") or storage.get("folder_name") or "13_Згенеровані документи"
    else:
        value = storage.get("folder_name") or "13_Згенеровані документи"
    return Path(str(value))


def definition_manifest(metadata: Mapping[str, Any]) -> dict:
    document = metadata.get("document", {})
    return {
        "schema": metadata.get("schema", "1.0"),
        "id": document.get("id", ""),
        "version": document.get("version", "1.0"),
        "title": document.get("title", ""),
        "category": document.get("category", ""),
        "status": document.get("status", "active"),
        "language": document.get("language", "uk"),
        "jurisdiction": document.get("jurisdiction", "UA"),
        "formats": list(metadata.get("output", {}).get("formats") or []),
        "workflow_actions": list(metadata.get("workflow", {}).get("actions") or []),
        "source_types": list(metadata.get("sources", {}).get("allowed") or []),
        "history_enabled": bool(metadata.get("history", {}).get("enabled", False)),
        "ai_enabled": bool(metadata.get("ai", {}).get("enabled", False)),
    }
