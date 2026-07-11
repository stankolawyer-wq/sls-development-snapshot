"""Enterprise DOCX marker discovery and coverage reporting.

Sprint 5.5B Stage 2.2A.

The module has no dependency on Django views and keeps the public functions
introduced in Stage 2.1. It scans all WordprocessingML parts, joins text split
across runs, builds marker occurrences/tree/groups, detects duplicate use and
uses a small process-local cache keyed by file path, size and modification time.
"""
from __future__ import annotations

import re
import zipfile
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from threading import RLock
from typing import Any, Mapping
from xml.etree import ElementTree

MARKER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")
_WORD_XML_PREFIX = "word/"
_XML_SUFFIX = ".xml"

_CACHE_LOCK = RLock()
_SCAN_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}
_CACHE_LIMIT = 64


def normalize_marker(value: object) -> str:
    """Return a canonical marker name without braces."""
    text = str(value or "").strip()
    match = MARKER_RE.search(text)
    return match.group(1) if match else text.strip("{} ")


def marker_kind(marker: str) -> str:
    """Classify a marker by its first namespace segment."""
    normalized = normalize_marker(marker)
    if not normalized:
        return "unknown"
    root = normalized.split(".", 1)[0].lower()
    aliases = {
        "case": "case",
        "court": "court",
        "judge": "court",
        "client": "client",
        "applicant": "client",
        "claimant": "client",
        "defendant": "client",
        "contract": "contract",
        "service": "service",
        "document": "document",
        "statement": "document",
        "manual": "manual",
        "custom": "manual",
        "computed": "computed",
    }
    return aliases.get(root, root or "unknown")


def _part_kind(name: str) -> str:
    filename = Path(name).name.lower()
    if filename == "document.xml":
        return "document"
    if filename.startswith("header"):
        return "header"
    if filename.startswith("footer"):
        return "footer"
    if filename.startswith("footnotes"):
        return "footnotes"
    if filename.startswith("endnotes"):
        return "endnotes"
    if filename.startswith("comments"):
        return "comments"
    if filename.startswith("glossary"):
        return "glossary"
    return "other"


def _xml_text(payload: bytes) -> str:
    """Join all XML text nodes, including markers split across DOCX runs."""
    try:
        root = ElementTree.fromstring(payload)
        return "".join(root.itertext())
    except ElementTree.ParseError:
        raw = payload.decode("utf-8", errors="ignore")
        return re.sub(r"<[^>]+>", "", raw)


def _cache_key(path: Path) -> tuple[str, int, int]:
    stat = path.stat()
    return (str(path.resolve()), stat.st_size, stat.st_mtime_ns)


def clear_marker_cache(path: Path | None = None) -> None:
    """Clear all cached scans or only entries belonging to one DOCX path."""
    with _CACHE_LOCK:
        if path is None:
            _SCAN_CACHE.clear()
            return
        resolved = str(path.resolve())
        for key in [item for item in _SCAN_CACHE if item[0] == resolved]:
            _SCAN_CACHE.pop(key, None)


def _remember(key: tuple[str, int, int], payload: dict[str, Any]) -> None:
    with _CACHE_LOCK:
        # Remove stale revisions of the same file.
        for old_key in [item for item in _SCAN_CACHE if item[0] == key[0] and item != key]:
            _SCAN_CACHE.pop(old_key, None)
        if len(_SCAN_CACHE) >= _CACHE_LIMIT:
            _SCAN_CACHE.pop(next(iter(_SCAN_CACHE)), None)
        _SCAN_CACHE[key] = deepcopy(payload)


def scan_docx_marker_details(path: Path | None, *, use_cache: bool = True) -> dict[str, Any]:
    """Return a detailed, JSON-serializable scan of every marker occurrence."""
    empty = {
        "template_path": str(path or ""),
        "template_exists": False,
        "valid_docx": False,
        "markers": [],
        "occurrences": [],
        "duplicates": [],
        "groups": {},
        "tree": {},
        "parts": [],
        "summary": {"unique": 0, "occurrences": 0, "duplicates": 0, "parts": 0},
    }
    if not path or not path.exists() or not path.is_file() or path.suffix.lower() != ".docx":
        return empty

    try:
        key = _cache_key(path)
    except OSError:
        return empty

    if use_cache:
        with _CACHE_LOCK:
            cached = _SCAN_CACHE.get(key)
        if cached is not None:
            return deepcopy(cached)

    occurrences: list[dict[str, Any]] = []
    parts: list[dict[str, Any]] = []
    try:
        with zipfile.ZipFile(path) as archive:
            for name in sorted(archive.namelist()):
                if not (name.startswith(_WORD_XML_PREFIX) and name.endswith(_XML_SUFFIX)):
                    continue
                text = _xml_text(archive.read(name))
                matches = list(MARKER_RE.finditer(text))
                if matches:
                    parts.append({"name": name, "kind": _part_kind(name), "marker_count": len(matches)})
                for index, match in enumerate(matches, start=1):
                    marker = normalize_marker(match.group(1))
                    occurrences.append({
                        "marker": marker,
                        "raw": match.group(0),
                        "part": name,
                        "part_kind": _part_kind(name),
                        "index_in_part": index,
                        "offset": match.start(),
                        "kind": marker_kind(marker),
                    })
    except (OSError, zipfile.BadZipFile, KeyError):
        result = dict(empty)
        result.update({"template_path": str(path), "template_exists": True})
        return result

    counts = Counter(item["marker"] for item in occurrences)
    markers = sorted(counts)
    duplicates = [
        {"marker": marker, "count": count}
        for marker, count in sorted(counts.items())
        if count > 1
    ]

    grouped: dict[str, list[str]] = defaultdict(list)
    tree: dict[str, Any] = {}
    for marker in markers:
        grouped[marker_kind(marker)].append(marker)
        node = tree
        for segment in marker.split("."):
            node = node.setdefault(segment, {})

    result = {
        "template_path": str(path),
        "template_exists": True,
        "valid_docx": True,
        "markers": markers,
        "occurrences": occurrences,
        "duplicates": duplicates,
        "groups": {key: value for key, value in sorted(grouped.items())},
        "tree": tree,
        "parts": parts,
        "summary": {
            "unique": len(markers),
            "occurrences": len(occurrences),
            "duplicates": len(duplicates),
            "parts": len(parts),
        },
    }
    if use_cache:
        _remember(key, result)
    return deepcopy(result)


def scan_docx_markers(path: Path | None) -> list[str]:
    """Backward-compatible unique marker list."""
    return list(scan_docx_marker_details(path).get("markers", []))


def mapped_marker_occurrences(definition: Mapping[str, Any]) -> list[dict[str, str]]:
    """Collect declared mappings without collapsing duplicates."""
    result: list[dict[str, str]] = []
    render = definition.get("render", {}) or {}

    for marker, source in (render.get("scalars", {}) or {}).items():
        normalized = normalize_marker(marker)
        if normalized:
            result.append({"marker": normalized, "section": "scalars", "source": str(source or "")})

    for section in ("blocks", "conditionals"):
        for item in render.get(section, []) or []:
            if not isinstance(item, Mapping):
                continue
            normalized = normalize_marker(item.get("marker", ""))
            if normalized:
                result.append({
                    "marker": normalized,
                    "section": section,
                    "source": str(item.get("source") or item.get("field") or item.get("expression") or ""),
                })
    return result


def mapped_markers(definition: Mapping[str, Any]) -> list[str]:
    """Backward-compatible unique mapped marker list."""
    return sorted({item["marker"] for item in mapped_marker_occurrences(definition)})


def build_marker_report(definition: Mapping[str, Any], template_path: Path | None) -> dict[str, Any]:
    """Build an enterprise marker coverage report while preserving old keys."""
    scan = scan_docx_marker_details(template_path)
    mapped_occurrences = mapped_marker_occurrences(definition)
    mapped_counts = Counter(item["marker"] for item in mapped_occurrences)
    mapped = sorted(mapped_counts)
    docx = list(scan["markers"])
    docx_set = set(docx)
    mapped_set = set(mapped)

    duplicate_mappings = [
        {"marker": marker, "count": count}
        for marker, count in sorted(mapped_counts.items())
        if count > 1
    ]
    marker_rows = []
    for marker in sorted(docx_set | mapped_set):
        marker_rows.append({
            "marker": marker,
            "kind": marker_kind(marker),
            "in_docx": marker in docx_set,
            "mapped": marker in mapped_set,
            "docx_occurrences": sum(1 for item in scan["occurrences"] if item["marker"] == marker),
            "mapping_occurrences": mapped_counts.get(marker, 0),
            "status": (
                "mapped" if marker in docx_set and marker in mapped_set
                else "unmapped" if marker in docx_set
                else "dead_mapping"
            ),
        })

    return {
        # Stage 2.1 compatibility contract.
        "template_path": str(template_path or ""),
        "template_exists": bool(scan["template_exists"]),
        "docx_markers": docx,
        "mapped_markers": mapped,
        "unmapped_docx": sorted(docx_set - mapped_set),
        "mapping_without_docx": sorted(mapped_set - docx_set),
        "coverage": {
            "total_docx": len(docx),
            "mapped_docx": len(docx_set & mapped_set),
            "unmapped_docx": len(docx_set - mapped_set),
            "mapping_without_docx": len(mapped_set - docx_set),
        },
        # Stage 2.2A enterprise diagnostics.
        "valid_docx": bool(scan["valid_docx"]),
        "marker_rows": marker_rows,
        "marker_tree": scan["tree"],
        "marker_groups": scan["groups"],
        "marker_occurrences": scan["occurrences"],
        "docx_duplicates": scan["duplicates"],
        "duplicate_mappings": duplicate_mappings,
        "mapped_occurrences": mapped_occurrences,
        "parts": scan["parts"],
        "summary": {
            **scan["summary"],
            "mapped": len(docx_set & mapped_set),
            "unmapped": len(docx_set - mapped_set),
            "dead_mappings": len(mapped_set - docx_set),
            "duplicate_mappings": len(duplicate_mappings),
        },
    }
