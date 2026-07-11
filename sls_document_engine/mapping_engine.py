"""Enterprise marker-to-context mapping engine for SLS Document Platform.

Sprint 5.5B Stage 2.2B.

This module is deliberately framework-light and has no persistence or view
dependencies. It converts DOCX markers and Scenario render mappings into a
stable mapping plan that can later be consumed by Designer, Preview and the
Document Engine.

It does not mutate scenario definitions and does not render DOCX files.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field as dataclass_field
from typing import Any, Iterable, Mapping, Sequence

from .docx_marker_service import normalize_marker


MAPPING_STATUSES = {
    "mapped",
    "manual",
    "computed",
    "unmapped",
    "invalid",
}

MAPPING_SOURCES = {
    "case",
    "client",
    "contract",
    "service",
    "manual",
    "computed",
    "system",
    "unknown",
}


@dataclass(frozen=True)
class MappingIssue:
    level: str
    code: str
    marker: str
    message: str
    path: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class MappingCandidate:
    """One possible source for a DOCX marker."""

    source: str
    field: str
    confidence: int
    label: str = ""
    transform: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MappingEntry:
    """Normalized mapping row for one DOCX marker."""

    marker: str
    status: str = "unmapped"
    source: str = "unknown"
    field: str = ""
    transform: str = ""
    value_type: str = "text"
    required: bool = False
    editable: bool = True
    label: str = ""
    candidates: list[MappingCandidate] = dataclass_field(default_factory=list)
    issues: list[MappingIssue] = dataclass_field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "marker": self.marker,
            "status": self.status,
            "source": self.source,
            "field": self.field,
            "transform": self.transform,
            "value_type": self.value_type,
            "required": self.required,
            "editable": self.editable,
            "label": self.label,
            "candidates": [item.to_dict() for item in self.candidates],
            "issues": [item.to_dict() for item in self.issues],
        }


@dataclass
class MappingPlan:
    """Stable JSON-serializable mapping result."""

    entries: list[MappingEntry]
    issues: list[MappingIssue]
    summary: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "entries": [entry.to_dict() for entry in self.entries],
            "issues": [issue.to_dict() for issue in self.issues],
            "summary": dict(self.summary),
        }


def _iter_fields(scenario: Mapping[str, Any]) -> Iterable[dict[str, Any]]:
    for group in scenario.get("groups", []) or []:
        if not isinstance(group, Mapping):
            continue
        for item in group.get("fields", []) or []:
            if isinstance(item, Mapping):
                yield dict(item)


def _field_index(scenario: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for item in _iter_fields(scenario):
        key = str(item.get("key") or item.get("name") or "").strip()
        if key and key not in result:
            result[key] = item
    return result


def _normalize_source(value: Any) -> str:
    source = str(value or "").strip().lower()
    return source if source in MAPPING_SOURCES else "unknown"


def _mapping_payload(raw: Any) -> dict[str, Any]:
    """Normalize legacy string mappings and enterprise object mappings."""
    if isinstance(raw, Mapping):
        return dict(raw)
    if raw is None:
        return {}
    text = str(raw).strip()
    if not text:
        return {}

    # Legacy scalar mapping: "{{marker}}": "field_name"
    return {"field": text}


def _source_from_field(field_name: str, declared: Any = "") -> str:
    declared_source = _normalize_source(declared)
    if declared_source != "unknown":
        return declared_source

    prefix = field_name.split(".", 1)[0].strip().lower() if "." in field_name else ""
    aliases = {
        "case": "case",
        "court": "case",
        "judge": "case",
        "hearing": "case",
        "client": "client",
        "applicant": "client",
        "claimant": "client",
        "defendant": "client",
        "contract": "contract",
        "service": "service",
        "document": "system",
        "bureau": "system",
        "system": "system",
        "manual": "manual",
        "computed": "computed",
    }
    return aliases.get(prefix, "unknown")


def _status_for(source: str, field_name: str, payload: Mapping[str, Any]) -> str:
    explicit = str(payload.get("status") or "").strip().lower()
    if explicit in MAPPING_STATUSES:
        return explicit
    if source == "manual":
        return "manual"
    if source == "computed":
        return "computed"
    if field_name:
        return "mapped"
    return "unmapped"


def _field_marker_map(scenario: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Index scenario fields by their explicit marker and by field key."""
    result: dict[str, dict[str, Any]] = {}
    for item in _iter_fields(scenario):
        key = str(item.get("key") or item.get("name") or "").strip()
        marker = normalize_marker(item.get("marker") or key)
        if marker and marker not in result:
            result[marker] = item
        if key and key not in result:
            result[key] = item
    return result


def collect_declared_mappings(scenario: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Collect scalar, block, conditional and explicit field mappings."""
    declared: dict[str, dict[str, Any]] = {}
    render = scenario.get("render", {}) or {}

    scalars = render.get("scalars", {}) or {}
    if isinstance(scalars, Mapping):
        for raw_marker, raw_payload in scalars.items():
            marker = normalize_marker(raw_marker)
            if marker:
                declared[marker] = _mapping_payload(raw_payload)

    for section in ("blocks", "conditionals"):
        for item in render.get(section, []) or []:
            if not isinstance(item, Mapping):
                continue
            marker = normalize_marker(item.get("marker"))
            if not marker:
                continue
            payload = dict(item)
            payload.setdefault("mapping_kind", section[:-1])
            declared.setdefault(marker, payload)

    # Smart Form fields describe the user-facing form, not DOCX render
    # mappings. Scenario Engine adds a default ``marker`` to every normalized
    # field, so treating all fields as mappings creates false dead mappings.
    # The canonical mapping source of truth is render.scalars / blocks /
    # conditionals only.
    return declared


def _candidate_catalog(scenario: Mapping[str, Any]) -> list[MappingCandidate]:
    """Build deterministic candidates from scenario fields/autofill metadata."""
    candidates: list[MappingCandidate] = []
    seen: set[tuple[str, str]] = set()

    for item in _iter_fields(scenario):
        key = str(item.get("key") or item.get("name") or "").strip()
        autofill = item.get("autofill", []) or []
        if isinstance(autofill, str):
            autofill = [autofill]
        values = [str(value).strip() for value in autofill if str(value).strip()]
        if key:
            values.append(key)

        for index, field_name in enumerate(values):
            source = _source_from_field(field_name, item.get("source"))
            pair = (source, field_name)
            if pair in seen:
                continue
            seen.add(pair)
            candidates.append(
                MappingCandidate(
                    source=source,
                    field=field_name,
                    confidence=100 if index == 0 and autofill else 80,
                    label=str(item.get("label") or key),
                    transform=str(item.get("transform") or ""),
                )
            )
    return candidates


def suggest_candidates(
    marker: str,
    scenario: Mapping[str, Any],
    *,
    limit: int = 5,
) -> list[MappingCandidate]:
    """Return ranked deterministic suggestions without AI or database access."""
    normalized = normalize_marker(marker)
    if not normalized:
        return []

    marker_tokens = [token for token in normalized.lower().replace("-", ".").replace("_", ".").split(".") if token]
    catalog = _candidate_catalog(scenario)
    ranked: list[tuple[int, MappingCandidate]] = []

    for candidate in catalog:
        field_tokens = [
            token
            for token in candidate.field.lower().replace("-", ".").replace("_", ".").split(".")
            if token
        ]
        score = 0
        if candidate.field.lower() == normalized.lower():
            score = 100
        elif marker_tokens and field_tokens:
            overlap = len(set(marker_tokens) & set(field_tokens))
            score = min(95, 30 + overlap * 25)
            if marker_tokens[-1] == field_tokens[-1]:
                score += 20
            if marker_tokens[0] == field_tokens[0]:
                score += 10
        if score > 0:
            ranked.append(
                (
                    min(100, score),
                    MappingCandidate(
                        source=candidate.source,
                        field=candidate.field,
                        confidence=min(100, score),
                        label=candidate.label,
                        transform=candidate.transform,
                    ),
                )
            )

    ranked.sort(key=lambda item: (-item[0], item[1].source, item[1].field))
    return [candidate for _, candidate in ranked[: max(0, limit)]]


def build_mapping_plan(
    markers: Sequence[str],
    scenario: Mapping[str, Any],
    *,
    include_suggestions: bool = True,
) -> MappingPlan:
    """Build one normalized mapping row per unique DOCX marker."""
    normalized_markers: list[str] = []
    seen_markers: set[str] = set()
    issues: list[MappingIssue] = []

    for raw_marker in markers:
        marker = normalize_marker(raw_marker)
        if not marker:
            issues.append(
                MappingIssue(
                    level="warning",
                    code="empty_marker",
                    marker="",
                    message="Порожній маркер проігноровано.",
                )
            )
            continue
        if marker in seen_markers:
            issues.append(
                MappingIssue(
                    level="warning",
                    code="duplicate_docx_marker",
                    marker=marker,
                    message="Маркер повторюється у вхідному списку.",
                )
            )
            continue
        seen_markers.add(marker)
        normalized_markers.append(marker)

    declared = collect_declared_mappings(scenario)
    scenario_fields = _field_index(scenario)
    marker_fields = _field_marker_map(scenario)
    entries: list[MappingEntry] = []

    for marker in normalized_markers:
        payload = dict(declared.get(marker, {}))
        mapping_kind = str(payload.get("mapping_kind") or "").strip()
        declared_source = str(payload.get("source") or "").strip()

        field_name = str(
            payload.get("field")
            or payload.get("path")
            or payload.get("source_field")
            or (
                declared_source
                if mapping_kind == "block"
                and declared_source.lower() not in MAPPING_SOURCES
                else ""
            )
            or ""
        ).strip()

        # A block assembled from conditional items is a valid computed mapping
        # even though it has no direct source field.
        if (
            mapping_kind == "block"
            and not field_name
            and (payload.get("items") or payload.get("expression"))
        ):
            payload.setdefault("status", "computed")
            payload["source"] = "computed"

        field_meta = marker_fields.get(marker) or scenario_fields.get(field_name) or {}
        source = _source_from_field(field_name, payload.get("source"))
        status = _status_for(source, field_name, payload)
        entry_issues: list[MappingIssue] = []

        if status == "mapped" and source == "unknown":
            entry_issues.append(
                MappingIssue(
                    level="warning",
                    code="unknown_source",
                    marker=marker,
                    message="Для зіставлення не вдалося визначити джерело SLS.",
                    path=f"render.scalars.{marker}",
                )
            )

        if not field_name and status in {"unmapped", "invalid"}:
            entry_issues.append(
                MappingIssue(
                    level="warning",
                    code="unmapped_marker",
                    marker=marker,
                    message="DOCX-маркер не має налаштованого зіставлення.",
                )
            )

        transform = str(
            payload.get("transform")
            or payload.get("filter")
            or field_meta.get("transform")
            or ""
        ).strip()

        entry = MappingEntry(
            marker=marker,
            status=status,
            source=source,
            field=field_name,
            transform=transform,
            value_type=str(payload.get("type") or field_meta.get("type") or "text"),
            required=bool(payload.get("required", field_meta.get("required", False))),
            editable=bool(payload.get("editable", field_meta.get("editable", True))),
            label=str(payload.get("label") or field_meta.get("label") or marker),
            candidates=suggest_candidates(marker, scenario) if include_suggestions and not field_name else [],
            issues=entry_issues,
        )
        entries.append(entry)
        issues.extend(entry_issues)

    docx_set = set(normalized_markers)
    for marker in sorted(set(declared) - docx_set):
        issues.append(
            MappingIssue(
                level="warning",
                code="dead_mapping",
                marker=marker,
                message="Зіставлення існує у сценарії, але відповідного маркера немає у DOCX.",
                path=f"render.scalars.{marker}",
            )
        )

    summary = {
        "total": len(entries),
        "mapped": sum(1 for entry in entries if entry.status == "mapped"),
        "manual": sum(1 for entry in entries if entry.status == "manual"),
        "computed": sum(1 for entry in entries if entry.status == "computed"),
        "unmapped": sum(1 for entry in entries if entry.status == "unmapped"),
        "invalid": sum(1 for entry in entries if entry.status == "invalid"),
        "issues": len(issues),
        "dead_mappings": sum(1 for issue in issues if issue.code == "dead_mapping"),
    }
    return MappingPlan(entries=entries, issues=issues, summary=summary)


def resolve_mapping_value(
    entry: MappingEntry | Mapping[str, Any],
    context: Mapping[str, Any],
    manual_data: Mapping[str, Any] | None = None,
) -> Any:
    """Resolve a mapped value from nested or flat context without transforms.

    Transform execution belongs to Sprint 5.5C. This helper intentionally
    resolves only direct paths and preserves a predictable security boundary.
    """
    manual_data = manual_data or {}
    payload = entry.to_dict() if isinstance(entry, MappingEntry) else dict(entry)
    status = str(payload.get("status") or "")
    field_name = str(payload.get("field") or "").strip()
    marker = normalize_marker(payload.get("marker"))

    if status == "manual":
        if marker in manual_data:
            return manual_data[marker]
        if field_name in manual_data:
            return manual_data[field_name]
        return None

    if not field_name:
        return None

    if field_name in context:
        return context[field_name]

    current: Any = context
    for part in field_name.split("."):
        if isinstance(current, Mapping) and part in current:
            current = current[part]
        else:
            return None
    return current


def mapping_plan_json(
    markers: Sequence[str],
    scenario: Mapping[str, Any],
    *,
    include_suggestions: bool = True,
) -> dict[str, Any]:
    """Convenience wrapper for JSON APIs."""
    return build_mapping_plan(
        markers,
        scenario,
        include_suggestions=include_suggestions,
    ).to_dict()
