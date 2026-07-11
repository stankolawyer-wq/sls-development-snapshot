"""Enterprise declarative Scenario Engine for SLS Document Platform.

A document type is added with a DOCX template plus JSON/YAML scenario. The
engine owns schema loading, validation, normalization, field metadata,
conditional logic and declarative render instructions. It does not import or
know any concrete document form.
"""
from __future__ import annotations

import copy
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping

from django.conf import settings

from .metadata_engine import (
    definition_manifest,
    normalize_metadata,
    validate_metadata,
)

logger = logging.getLogger(__name__)

SUPPORTED_FIELD_TYPES = {
    "text", "textarea", "richtext", "date", "datetime", "number", "money",
    "boolean", "checkbox", "email", "phone", "address", "select",
    "multiselect", "person", "court", "judge", "client", "contract", "case",
    "file", "attachments", "repeater", "static_block", "hidden",
}


class ScenarioError(ValueError):
    pass


@dataclass(frozen=True)
class ScenarioIssue:
    level: str
    path: str
    message: str


def _scenario_dirs() -> list[Path]:
    """Canonical scenario roots only; application folders are no longer runtime sources."""
    base_dir = Path(getattr(settings, "BASE_DIR", Path.cwd()))
    configured = getattr(settings, "SLS_DOCUMENT_SCENARIO_DIRS", []) or []
    return [base_dir / "document_scenarios", *[Path(p) for p in configured]]


def _read_yaml(path: Path) -> dict:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise ScenarioError(
            f"YAML scenario requires PyYAML (pip install PyYAML): {path.name}"
        ) from exc
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data or {}


def _read_scenario(path: Path) -> dict:
    if path.suffix.lower() == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    if path.suffix.lower() in {".yaml", ".yml"}:
        return _read_yaml(path)
    raise ScenarioError(f"Unsupported scenario format: {path.suffix}")


def _deep_merge(base: dict, override: Mapping[str, Any]) -> dict:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, Mapping) and isinstance(result.get(key), Mapping):
            result[key] = _deep_merge(dict(result[key]), value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _normalize_legacy(data: dict, code: str) -> dict:
    """Accept Sprint 5.0 scenarios and normalize to the enterprise schema."""
    result = copy.deepcopy(data)
    result.setdefault("code", code)
    document = result.setdefault("document", {})
    document.setdefault("id", result.get("code", code))
    document.setdefault("title", result.get("title", code))
    document.setdefault("category", result.get("category", "Інше"))
    document.setdefault("description", result.get("description", ""))
    document.setdefault("version", result.get("version", "1.0"))
    document.setdefault("template", result.get("template", ""))
    document.setdefault("output_title", result.get("output_title", document["title"]))

    source_config = result.get("sources")
    source_types = result.get("source_types") or source_config or ["case", "contract", "client", "service"]
    if isinstance(source_config, Mapping):
        result["sources"] = copy.deepcopy(dict(source_config))
        result["sources"].setdefault("allowed", list(source_config.get("allowed", [])))
        result["sources"].setdefault("required", False)
    else:
        if isinstance(source_types, Mapping):
            source_types = source_types.get("allowed", [])
        result["sources"] = {"allowed": list(source_types), "required": False}

    if not result.get("groups") and result.get("fields"):
        result["groups"] = [{"key": "main", "title": "Дані документа", "fields": result["fields"]}]

    for group in result.get("groups", []):
        group.setdefault("key", re.sub(r"\W+", "_", group.get("title", "group")).strip("_").lower())
        group.setdefault("title", group["key"])
        group.setdefault("visible_if", "")
        for field in group.get("fields", []):
            if "name" not in field and "key" in field:
                field["name"] = field["key"]
            if "key" not in field and "name" in field:
                field["key"] = field["name"]
            if field.get("type") == "checkbox":
                field["type"] = "boolean"
            field.setdefault("type", "text")
            field.setdefault("label", field.get("name", ""))
            field.setdefault("required", False)
            field.setdefault("editable", True)
            field.setdefault("validation", {})
            field.setdefault("autofill", [])
            if isinstance(field["autofill"], str):
                field["autofill"] = [field["autofill"]]
            field.setdefault("visible_if", "")
            field.setdefault("readonly_when_autofilled", False)
            field.setdefault("marker", "{{" + field["key"] + "}}")
            if field["type"] == "repeater":
                field.setdefault("fields", [])

    result.setdefault("render", {})
    result["render"].setdefault("scalars", result.get("markers", {}))
    result["render"].setdefault("computed", [])
    result["render"].setdefault("blocks", [])
    result["render"].setdefault("conditionals", [])
    result.setdefault("validation", {})
    result.setdefault("ui", {})
    result["ui"].setdefault("submit_label", "Згенерувати фінальний DOCX")

    # Sprint 5.2B: every scenario is normalized into a complete Document
    # Definition. Root aliases remain for backward compatibility.
    metadata = normalize_metadata(result, code)
    result["metadata"] = metadata
    result["schema"] = metadata["schema"]
    result["document"] = metadata["document"]
    result["sources"] = metadata["sources"]
    result["output"] = metadata["output"]
    result["storage"] = metadata["storage"]
    result["workflow"] = metadata["workflow"]
    result["permissions"] = metadata["permissions"]
    result["history"] = metadata["history"]
    result["ai"] = metadata["ai"]
    result["ui"] = _deep_merge(metadata["ui"], result.get("ui", {}))
    return result


def iter_fields(scenario: Mapping[str, Any]) -> Iterable[dict]:
    for group in scenario.get("groups", []):
        for field in group.get("fields", []):
            yield field


def field_map(scenario: Mapping[str, Any]) -> Dict[str, dict]:
    return {str(f["key"]): f for f in iter_fields(scenario)}


def validate_scenario(scenario: Mapping[str, Any]) -> list[ScenarioIssue]:
    issues: list[ScenarioIssue] = []
    document = scenario.get("document", {})
    for key in ("id", "title", "template"):
        if not document.get(key):
            issues.append(ScenarioIssue("error", f"document.{key}", "Обов'язкове значення відсутнє"))
    allowed = scenario.get("sources", {}).get("allowed", [])
    if not isinstance(allowed, list) or not allowed:
        issues.append(ScenarioIssue("error", "sources.allowed", "Потрібно визначити хоча б одне джерело"))
    seen: set[str] = set()
    for index, field in enumerate(iter_fields(scenario)):
        key = str(field.get("key", ""))
        path = f"fields[{index}]"
        if not key:
            issues.append(ScenarioIssue("error", path, "Поле не має key"))
        elif key in seen:
            issues.append(ScenarioIssue("error", path, f"Дубльований key: {key}"))
        seen.add(key)
        field_type = field.get("type", "text")
        if field_type not in SUPPORTED_FIELD_TYPES:
            issues.append(ScenarioIssue("error", f"{path}.type", f"Непідтримуваний тип: {field_type}"))
        if field_type in {"select", "multiselect"} and not field.get("choices"):
            issues.append(ScenarioIssue("warning", f"{path}.choices", "Поле вибору не має choices"))
        if field_type == "repeater" and not field.get("fields"):
            issues.append(ScenarioIssue("error", f"{path}.fields", "Repeater не має вкладених полів"))
    for issue in validate_metadata(scenario.get("metadata") or normalize_metadata(scenario, str(scenario.get("code") or document.get("id") or "document"))):
        issues.append(ScenarioIssue(issue.level, issue.path, issue.message))
    return issues


def _load_external_scenarios() -> Dict[str, dict]:
    """Load only document_scenarios/<code>/scenario.(json|yaml|yml)."""
    loaded: Dict[str, dict] = {}
    for root in _scenario_dirs():
        if not root.exists():
            continue
        for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".") and not p.name.startswith("_")):
            path = next((folder / name for name in ("scenario.yaml", "scenario.yml", "scenario.json") if (folder / name).is_file()), None)
            if path is None:
                continue
            try:
                raw = _read_scenario(path)
                code = str(raw.get("code") or raw.get("document", {}).get("id") or folder.name)
                scenario = _normalize_legacy(raw, code)
                errors = [i for i in validate_scenario(scenario) if i.level == "error"]
                if errors:
                    raise ScenarioError("; ".join(f"{i.path}: {i.message}" for i in errors))
                loaded[code] = scenario
            except Exception as exc:
                logger.exception("Cannot load canonical SLS scenario %s: %s", path, exc)
    return loaded


def get_scenarios() -> Dict[str, dict]:
    scenarios = _load_external_scenarios()
    for code, data in scenarios.items():
        data["code"] = code
        data["title"] = data["document"]["title"]
        data["description"] = data["document"].get("description", "")
        data["category"] = data["document"].get("category", "")
        data["template"] = data["document"].get("template", "")
        data["output_title"] = data["document"].get("output_title", data["title"])
        data["source_types"] = data["sources"]["allowed"]
        data["definition"] = definition_manifest(data["metadata"])
    return scenarios


def get_scenario(code: str) -> dict:
    scenario = get_scenarios().get(code)
    if scenario is None:
        raise KeyError(code)
    return copy.deepcopy(scenario)


def scenario_manifest() -> list[dict]:
    manifest = []
    for code, sc in get_scenarios().items():
        item = definition_manifest(sc["metadata"])
        item.update({
            "code": code,
            "template": sc.get("template", ""),
            "field_count": sum(1 for _ in iter_fields(sc)),
        })
        manifest.append(item)
    return manifest


# Compatibility: existing imports still work, while runtime code should call
# get_scenarios() so new files are picked up without server restart.
SCENARIOS = get_scenarios()

_CONDITION_RE = re.compile(r"^\s*([\w.]+)\s*(==|!=|in|not in|contains|truthy|falsy)?\s*(.*?)\s*$")


def _coerce_literal(value: str) -> Any:
    value = value.strip()
    if not value:
        return True
    if value.lower() in {"true", "так", "yes"}:
        return True
    if value.lower() in {"false", "ні", "no"}:
        return False
    if value.lower() in {"null", "none"}:
        return None
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        return value[1:-1]
    if value.startswith("["):
        try:
            return json.loads(value.replace("'", '"'))
        except Exception:
            return [v.strip() for v in value.strip("[]").split(",") if v.strip()]
    try:
        return int(value)
    except ValueError:
        return value


def value_at(data: Mapping[str, Any], path: str, default: Any = "") -> Any:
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


def evaluate_condition(expression: str | None, data: Mapping[str, Any]) -> bool:
    if not expression:
        return True
    expression = expression.strip()
    if expression.startswith("!") and " " not in expression:
        return not bool(value_at(data, expression[1:]))
    match = _CONDITION_RE.match(expression)
    if not match:
        return False
    path, operator, raw_expected = match.groups()
    actual = value_at(data, path)
    if not operator or operator == "truthy":
        return bool(actual)
    if operator == "falsy":
        return not bool(actual)
    expected = _coerce_literal(raw_expected)
    if operator == "==":
        return actual == expected or str(actual) == str(expected)
    if operator == "!=":
        return not (actual == expected or str(actual) == str(expected))
    if operator == "contains":
        return str(expected) in str(actual)
    if operator == "in":
        return actual in expected if isinstance(expected, (list, tuple, set)) else str(actual) in str(expected)
    if operator == "not in":
        return actual not in expected if isinstance(expected, (list, tuple, set)) else str(actual) not in str(expected)
    return False
