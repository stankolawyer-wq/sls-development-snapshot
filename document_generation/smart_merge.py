"""SLS Sprint 4.3 — Smart Merge Engine.

Рушій підстановки змінних у DOCX-шаблони Document Builder.
Працює поверх python-docx і спеціально обробляє ситуації, коли Word
розбиває одну змінну `{{ client_full_name }}` на кілька runs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, MutableMapping, Sequence

from docx import Document

VARIABLE_RE = re.compile(r"{{\s*([a-zA-Z0-9_\.]+)\s*}}")
ALT_VARIABLE_PATTERNS = [
    re.compile(r"\[\[\s*([a-zA-Z0-9_\.]+)\s*\]\]"),
    re.compile(r"«\s*([a-zA-Z0-9_\.]+)\s*»"),
]


@dataclass
class MergeResult:
    output_path: Path
    found_variables: List[str]
    missing_variables: List[str]
    replaced_count: int


def normalize_merge_value(value: Any) -> str:
    """Повертає безпечне текстове значення для вставки в DOCX."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Так" if value else "Ні"
    return str(value).strip()


def flatten_context(context: Mapping[str, Any]) -> Dict[str, str]:
    """Готує контекст до безпечної підстановки.

    Підтримує як прості ключі (`client_full_name`), так і вкладений доступ
    через крапку (`client.full_name`) для майбутнього розширення.
    """
    flat: Dict[str, str] = {}
    for key, value in context.items():
        flat[str(key)] = normalize_merge_value(value)
    return flat


def extract_variables_from_text(text: str) -> List[str]:
    variables = []
    for match in VARIABLE_RE.finditer(text or ""):
        variables.append(match.group(1).strip())
    for pattern in ALT_VARIABLE_PATTERNS:
        for match in pattern.finditer(text or ""):
            variables.append(match.group(1).strip())
    return variables


def _replace_text(text: str, context: Mapping[str, str]) -> tuple[str, List[str], List[str], int]:
    if not text:
        return text, [], [], 0

    found: List[str] = []
    missing: List[str] = []
    count = 0

    def repl(match: re.Match) -> str:
        nonlocal count
        key = match.group(1).strip()
        found.append(key)
        if key in context:
            count += 1
            return context[key]
        missing.append(key)
        return ""

    new_text = VARIABLE_RE.sub(repl, text)

    for pattern in ALT_VARIABLE_PATTERNS:
        new_text = pattern.sub(repl, new_text)

    return new_text, found, missing, count


def replace_in_paragraph(paragraph, context: Mapping[str, str]) -> tuple[List[str], List[str], int]:
    """Замінює змінні в одному абзаці, навіть якщо Word розбив змінну на runs.

    Для стабільності текст абзацу після заміни записується в перший run,
    решта runs очищуються. Стиль абзацу і базовий стиль першого run зберігаються.
    """
    if not paragraph.runs:
        return [], [], 0

    original = "".join(run.text for run in paragraph.runs)
    if "{{" not in original and "[[" not in original and "«" not in original:
        return [], [], 0

    rendered, found, missing, count = _replace_text(original, context)
    if rendered != original:
        paragraph.runs[0].text = rendered
        for run in paragraph.runs[1:]:
            run.text = ""
    return found, missing, count


def iter_all_tables(document) -> Iterable[Any]:
    for table in document.tables:
        yield table
    for section in document.sections:
        for table in section.header.tables:
            yield table
        for table in section.footer.tables:
            yield table


def iter_all_paragraphs(document) -> Iterable[Any]:
    for paragraph in document.paragraphs:
        yield paragraph
    for section in document.sections:
        for paragraph in section.header.paragraphs:
            yield paragraph
        for paragraph in section.footer.paragraphs:
            yield paragraph
    for table in iter_all_tables(document):
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    yield paragraph
                for nested_table in cell.tables:
                    for nested_row in nested_table.rows:
                        for nested_cell in nested_row.cells:
                            for nested_paragraph in nested_cell.paragraphs:
                                yield nested_paragraph


def collect_variables_from_docx(path: str | Path) -> List[str]:
    doc = Document(str(path))
    variables: List[str] = []
    for paragraph in iter_all_paragraphs(doc):
        variables.extend(extract_variables_from_text(paragraph.text))
    return sorted(set(variables))


def render_docx_template(template_path: str | Path, output_path: str | Path, context: Mapping[str, Any]) -> MergeResult:
    """Рендерить DOCX-шаблон у готовий файл.

    Підтримує змінні:
    - `{{ client_full_name }}` — основний стандарт SLS;
    - `[[ client_full_name ]]` — додатковий технічний формат;
    - `«client_full_name»` — зручний формат для Word-шаблонів.
    """
    template_path = Path(template_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    flat_context = flatten_context(context)
    doc = Document(str(template_path))

    found: List[str] = []
    missing: List[str] = []
    replaced_count = 0

    for paragraph in iter_all_paragraphs(doc):
        p_found, p_missing, p_count = replace_in_paragraph(paragraph, flat_context)
        found.extend(p_found)
        missing.extend(p_missing)
        replaced_count += p_count

    doc.save(str(output_path))

    return MergeResult(
        output_path=output_path,
        found_variables=sorted(set(found)),
        missing_variables=sorted(set(missing)),
        replaced_count=replaced_count,
    )
