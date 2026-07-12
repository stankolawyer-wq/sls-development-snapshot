"""DOCX structure extraction and safe marker injection."""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from docx import Document
from docx.document import Document as _Document
from docx.table import _Cell, Table
from docx.text.paragraph import Paragraph


@dataclass
class Segment:
    segment_id: str
    location: str
    text: str
    paragraph: Paragraph


def _iter_table_paragraphs(table: Table) -> Iterable[Paragraph]:
    for row in table.rows:
        for cell in row.cells:
            yield from _iter_container_paragraphs(cell)


def _iter_container_paragraphs(parent: _Document | _Cell) -> Iterable[Paragraph]:
    for paragraph in parent.paragraphs:
        yield paragraph
    for table in parent.tables:
        yield from _iter_table_paragraphs(table)


def iter_document_paragraphs(document: _Document) -> Iterable[tuple[str, Paragraph]]:
    index = 0
    for paragraph in _iter_container_paragraphs(document):
        index += 1
        yield f"body:{index}", paragraph
    for section_index, section in enumerate(document.sections, start=1):
        for part_name, container in (
            ("header", section.header),
            ("footer", section.footer),
            ("first_header", section.first_page_header),
            ("first_footer", section.first_page_footer),
            ("even_header", section.even_page_header),
            ("even_footer", section.even_page_footer),
        ):
            local = 0
            for paragraph in _iter_container_paragraphs(container):
                local += 1
                yield f"section:{section_index}:{part_name}:{local}", paragraph


def extract_segments(path: str | Path) -> tuple[_Document, list[Segment]]:
    document = Document(str(path))
    segments: list[Segment] = []
    for segment_id, paragraph in iter_document_paragraphs(document):
        text = paragraph.text
        if text and text.strip():
            segments.append(
                Segment(
                    segment_id=segment_id,
                    location=segment_id.split(":", 1)[0],
                    text=text,
                    paragraph=paragraph,
                )
            )
    return document, segments


def segments_for_ai(segments: list[Segment], *, max_chars: int = 120_000) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    used = 0
    for segment in segments:
        text = segment.text.strip()
        if not text:
            continue
        row = {"id": segment.segment_id, "text": text}
        size = len(text) + len(segment.segment_id) + 20
        if result and used + size > max_chars:
            break
        result.append(row)
        used += size
    return result


def _set_paragraph_text_preserving_first_run(paragraph: Paragraph, text: str) -> None:
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def replace_exact_text(paragraph: Paragraph, exact_text: str, replacement: str) -> bool:
    if not exact_text or exact_text not in paragraph.text:
        return False
    updated = paragraph.text.replace(exact_text, replacement, 1)
    _set_paragraph_text_preserving_first_run(paragraph, updated)
    return True


def inject_markers(
    *,
    source_path: str | Path,
    destination_path: str | Path,
    replacements: list[dict[str, Any]],
) -> dict[str, Any]:
    document, segments = extract_segments(source_path)
    by_id = {segment.segment_id: segment for segment in segments}
    applied: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    # Reverse longer fragments first within each segment.
    ordered = sorted(
        replacements,
        key=lambda item: (
            str(item.get("segment_id") or ""),
            -len(str(item.get("exact_text") or "")),
        ),
    )
    for item in ordered:
        segment_id = str(item.get("segment_id") or "")
        exact_text = str(item.get("exact_text") or "")
        marker = str(item.get("marker") or "").strip().strip("{} ")
        segment = by_id.get(segment_id)
        if not segment or not exact_text or not marker:
            skipped.append({**item, "reason": "invalid_replacement"})
            continue
        replacement = "{{ " + marker + " }}"
        if replace_exact_text(segment.paragraph, exact_text, replacement):
            applied.append({**item, "replacement": replacement})
        else:
            skipped.append({**item, "reason": "exact_text_not_found"})

    destination = Path(destination_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(destination))
    return {
        "applied": applied,
        "skipped": skipped,
        "applied_count": len(applied),
        "skipped_count": len(skipped),
    }
