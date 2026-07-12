from __future__ import annotations

from typing import Any


def analyze_case(context: dict[str, Any]) -> dict[str, Any]:
    case = context.get("case") or {}
    semantics = context.get("case_semantics") or {}
    related = context.get("related") or {}
    label = case.get("_label") or "Судова справа"

    role = (
        (semantics.get("procedural_role") or {}).get("display")
        or case.get("procedural_role_display")
        or case.get("status")
        or "не визначено"
    )
    stage = (
        (semantics.get("stage") or {}).get("display")
        or case.get("stage_display")
        or case.get("stage")
        or "не визначено"
    )

    chronology = []
    for hearing in related.get("hearings") or []:
        chronology.append({
            "date": str(
                hearing.get("date")
                or hearing.get("hearing_date")
                or hearing.get("scheduled_at")
                or ""
            ),
            "event": hearing.get("_label") or "Судове засідання",
            "source": (
                f"{hearing.get('_model')}#{hearing.get('_id')}"
            ),
        })

    gaps = []
    if not related.get("documents"):
        gaps.append({
            "circumstance": "Матеріали справи",
            "missing_evidence": "У контексті не знайдено документів.",
            "recommended_action": (
                "Додати ключові документи справи перед повним AI-аналізом."
            ),
        })

    return {
        "summary": (
            f"Mock-резюме справи: {label}. "
            "Повний юридичний аналіз не виконувався."
        ),
        "current_stage": stage,
        "procedural_role": role,
        "client_position": (
            "Потребує семантичного аналізу реальним AI provider."
        ),
        "opponent_position": (
            "Потребує семантичного аналізу реальним AI provider."
        ),
        "key_facts": [{
            "fact": label,
            "source": f"{case.get('_model')}#{case.get('_id')}",
            "confidence": 1.0,
        }],
        "chronology": chronology,
        "issues": [],
        "risks": [{
            "risk": "Неповний контекст",
            "level": "medium",
            "reason": (
                "Mock Provider не аналізує юридичний зміст документів."
            ),
            "mitigation": (
                "Підключити реальний AI provider і додати документи справи."
            ),
        }],
        "evidence_gaps": gaps,
        "next_actions": [{
            "title": "Перевірити повноту матеріалів справи",
            "reason": (
                "Без повного комплекту документів висновок обмежений."
            ),
            "priority": "high",
            "requires_approval": True,
            "tool_code": "legal.create_task_proposal",
            "payload": {
                "case_id": case.get("_id"),
                "title": "Перевірити повноту матеріалів справи",
            },
        }],
        "questions": [
            "Які процесуальні документи є ключовими для позиції клієнта?"
        ],
        "sources_used": context.get("sources") or [],
    }


def evidence_matrix(context: dict[str, Any]) -> dict[str, Any]:
    documents = (context.get("related") or {}).get("documents") or []
    rows = []
    for document in documents:
        rows.append({
            "circumstance": "Потребує визначення адвокатом",
            "evidence": document.get("_label") or "Документ",
            "source": f"{document.get('_model')}#{document.get('_id')}",
            "supports": "Потребує семантичного аналізу",
            "strength": "unknown",
            "contradictions": "",
            "gap": "",
            "recommended_action": "Перевірити зміст документа.",
        })
    return {
        "rows": rows,
        "summary": (
            "Mock evidence matrix створена лише за метаданими документів."
        ),
        "critical_gaps": (
            [] if documents else ["У SLS-контексті не знайдено документів."]
        ),
    }
