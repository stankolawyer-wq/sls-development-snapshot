from __future__ import annotations

CASE_ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "current_stage": {"type": "string"},
        "procedural_role": {"type": "string"},
        "client_position": {"type": "string"},
        "opponent_position": {"type": "string"},
        "key_facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "fact": {"type": "string"},
                    "source": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["fact", "source", "confidence"],
                "additionalProperties": False,
            },
        },
        "chronology": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "date": {"type": "string"},
                    "event": {"type": "string"},
                    "source": {"type": "string"},
                },
                "required": ["date", "event", "source"],
                "additionalProperties": False,
            },
        },
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "importance": {"type": "string"},
                    "source": {"type": "string"},
                },
                "required": [
                    "title",
                    "description",
                    "importance",
                    "source",
                ],
                "additionalProperties": False,
            },
        },
        "risks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "risk": {"type": "string"},
                    "level": {"type": "string"},
                    "reason": {"type": "string"},
                    "mitigation": {"type": "string"},
                },
                "required": [
                    "risk",
                    "level",
                    "reason",
                    "mitigation",
                ],
                "additionalProperties": False,
            },
        },
        "evidence_gaps": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "circumstance": {"type": "string"},
                    "missing_evidence": {"type": "string"},
                    "recommended_action": {"type": "string"},
                },
                "required": [
                    "circumstance",
                    "missing_evidence",
                    "recommended_action",
                ],
                "additionalProperties": False,
            },
        },
        "next_actions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "reason": {"type": "string"},
                    "priority": {"type": "string"},
                    "requires_approval": {"type": "boolean"},
                    "tool_code": {"type": "string"},
                    "payload": {
                        "type": "object",
                        "properties": {
                            "case_id": {"type": "string"},
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                        },
                        "required": [
                            "case_id",
                            "title",
                            "description",
                        ],
                        "additionalProperties": False,
                    },
                },
                "required": [
                    "title",
                    "reason",
                    "priority",
                    "requires_approval",
                    "tool_code",
                    "payload",
                ],
                "additionalProperties": False,
            },
        },
        "questions": {
            "type": "array",
            "items": {"type": "string"},
        },
        "sources_used": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "summary",
        "current_stage",
        "procedural_role",
        "client_position",
        "opponent_position",
        "key_facts",
        "chronology",
        "issues",
        "risks",
        "evidence_gaps",
        "next_actions",
        "questions",
        "sources_used",
    ],
    "additionalProperties": False,
}

EVIDENCE_MATRIX_SCHEMA = {
    "type": "object",
    "properties": {
        "rows": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "circumstance": {"type": "string"},
                    "evidence": {"type": "string"},
                    "source": {"type": "string"},
                    "supports": {"type": "string"},
                    "strength": {"type": "string"},
                    "contradictions": {"type": "string"},
                    "gap": {"type": "string"},
                    "recommended_action": {"type": "string"},
                },
                "required": [
                    "circumstance",
                    "evidence",
                    "source",
                    "supports",
                    "strength",
                    "contradictions",
                    "gap",
                    "recommended_action",
                ],
                "additionalProperties": False,
            },
        },
        "summary": {"type": "string"},
        "critical_gaps": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "rows",
        "summary",
        "critical_gaps",
    ],
    "additionalProperties": False,
}
