from __future__ import annotations

import re
from typing import Any

from .catalog import CANONICAL_FIELDS


PATTERNS = [
    (r"\bсправа\s*№?\s*([0-9A-Za-zА-Яа-яІіЇїЄєҐґ/_-]+)", "case.number", "Номер справи"),
    (r"\bпровадження\s*№?\s*([0-9A-Za-zА-Яа-яІіЇїЄєҐґ/_-]+)", "case.proceeding_number", "Номер провадження"),
    (r"\bсуддя[:\s]+([А-ЯІЇЄҐ][А-Яа-яІіЇїЄєҐґ'’.\- ]{3,90})", "judge.full_name", "Суддя"),
    (r"\bРНОКПП[:\s]+([0-9]{8,12})", "client.tax_number", "РНОКПП"),
    (r"\b(?:телефон|тел\.)[:\s]+([+0-9() \-]{7,25})", "client.phone", "Телефон"),
    (r"\b(?:email|e-mail)[:\s]+([^\s,;]+@[^\s,;]+)", "client.email", "Email"),
    (r"\b(?:сплачено|ціна позову|сума|вартість)[:\s]+([0-9][0-9 \u00a0.,]*)\s*(?:грн|гривень)", "document.amount", "Сума"),
    (r"\b([0-3]?\d[./][01]?\d[./](?:19|20)\d{2})\b", "document.date", "Дата"),
]

COURT_PATTERN = re.compile(
    r"([А-ЯІЇЄҐ][А-Яа-яІіЇїЄєҐґ'’\- ]{2,80}"
    r"(?:районний|міський|окружний|апеляційний|господарський|адміністративний)"
    r"\s+суд[^\n,]{0,80})",
    re.IGNORECASE,
)

PERSON_LABEL_PATTERNS = [
    (r"\bпозивач[:\s]+([А-ЯІЇЄҐ][А-Яа-яІіЇїЄєҐґ'’.\- ]{5,100})", "case.claimant_name", "Позивач"),
    (r"\bвідповідач[:\s]+([А-ЯІЇЄҐ][А-Яа-яІіЇїЄєҐґ'’.\- ]{5,100})", "case.respondent_name", "Відповідач"),
    (r"\bзаявник[:\s]+([А-ЯІЇЄҐ][А-Яа-яІіЇїЄєҐґ'’.\- ]{5,100})", "client.full_name", "Заявник"),
    (r"\bпредставник[:\s]+(?:адвокат\s+)?([А-ЯІЇЄҐ][А-Яа-яІіЇїЄєҐґ'’.\- ]{5,100})", "representative.full_name", "Представник"),
]


def _field_type(marker: str) -> str:
    if marker in CANONICAL_FIELDS:
        return CANONICAL_FIELDS[marker][1]
    if marker == "document.amount":
        return "money"
    if marker == "document.date":
        return "date"
    return "text"



_NAME_STOP_WORDS = {
    "обґрунтовує", "обґрунтовують", "вимоги", "вимогу", "просить",
    "зазначає", "зазначив", "стверджує", "вважає", "повідомляє",
    "подав", "подала", "звернувся", "звернулась", "відповідно",
    "відповідач", "позивач", "заявник", "представник",
}


def _looks_like_person_name(value: str) -> bool:
    """Conservative local check for Ukrainian personal names.

    Mock Analyzer must prefer false negatives over inventing a person field.
    """
    text = " ".join(value.strip().split())
    words = text.replace(".", " ").split()

    if not 2 <= len(words) <= 4:
        return False
    if any(word.lower() in _NAME_STOP_WORDS for word in words):
        return False
    if any(any(ch.isdigit() for ch in word) for word in words):
        return False

    capitalized = 0
    for word in words:
        clean = word.strip("'’-.")
        if not clean:
            continue
        if clean[0].isupper():
            capitalized += 1

    return capitalized >= 2


def _append_variable(
    variables: list[dict[str, Any]],
    seen: set[str],
    *,
    row: dict[str, str],
    exact: str,
    marker: str,
    label: str,
    confidence: float,
    source_type: str = "sls",
) -> None:
    exact = exact.strip(" \t\r\n,;")
    if not exact or marker in seen:
        return
    source_path = marker if marker in CANONICAL_FIELDS else marker.replace(".", "_")
    if marker not in CANONICAL_FIELDS:
        source_type = "manual"
    variables.append({
        "segment_id": row["id"],
        "exact_text": exact,
        "marker": marker,
        "label": label,
        "group": "Реквізити",
        "field_type": _field_type(marker),
        "source_type": source_type,
        "source_path": source_path,
        "required": True,
        "confidence": confidence,
        "rationale": "Виявлено локальним Mock Analyzer. Потребує перевірки адвокатом.",
    })
    seen.add(marker)


def analyze(rows: list[dict[str, str]]) -> dict[str, Any]:
    variables: list[dict[str, Any]] = []
    seen: set[str] = set()
    full_text = "\n".join(row["text"] for row in rows)

    for row in rows:
        text = row["text"]

        for pattern, marker, label in PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                _append_variable(
                    variables, seen, row=row, exact=match.group(1),
                    marker=marker, label=label, confidence=0.74,
                )

        court_match = COURT_PATTERN.search(text)
        if court_match:
            _append_variable(
                variables, seen, row=row, exact=court_match.group(1),
                marker="court.name", label="Найменування суду", confidence=0.78,
            )

        for pattern, marker, label in PERSON_LABEL_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match and _looks_like_person_name(match.group(1)):
                _append_variable(
                    variables, seen, row=row, exact=match.group(1),
                    marker=marker, label=label, confidence=0.70,
                )

    lower = full_text.lower()
    code, label = "legal.document", "Юридичний документ"
    for token, item_code, item_label in (
        ("адвокатський запит", "advocate_request", "Адвокатський запит"),
        ("позовна заява", "civil.claim", "Позовна заява"),
        ("відзив", "civil.response", "Відзив"),
        ("апеляційна скарга", "appeal.complaint", "Апеляційна скарга"),
        ("касаційна скарга", "cassation.complaint", "Касаційна скарга"),
        ("клопотання", "motion", "Клопотання"),
        ("заява", "statement", "Заява"),
    ):
        if token in lower:
            code, label = item_code, item_label
            break

    title = next(
        (row["text"].strip() for row in rows if 2 < len(row["text"].strip()) < 140),
        label,
    )

    warnings = [
        "Mock Provider виконує лише локальний pattern-based аналіз, а не повне семантичне розуміння.",
    ]
    if not variables:
        warnings.append(
            "У DOCX не знайдено реквізитів, які відповідають локальним правилам Mock Provider."
        )

    return {
        "document": {
            "title": title,
            "type_code": code,
            "type_label": label,
            "category": "legal",
            "summary": "Локальний Mock-аналіз без зовнішньої передачі даних.",
            "confidence": 0.65,
        },
        "variables": variables,
        "warnings": warnings,
    }
