from __future__ import annotations

import json
from typing import Any

from sls_ai_core.providers import provider_registry
from sls_ai_core.providers import mock_provider  # noqa: F401
try:
    from sls_ai_core.providers import openai_provider  # noqa: F401
except ImportError:
    openai_provider = None

from sls_ai_core.services.provider_config import resolve_provider

from .mock_analyzer import analyze_case, evidence_matrix
from .schemas import CASE_ANALYSIS_SCHEMA, EVIDENCE_MATRIX_SCHEMA


CASE_SYSTEM = """You are SLS Legal Intelligence for a Ukrainian law firm.

Analyze only the supplied SLS case context and knowledge excerpts.

Rules:
1. Never invent facts, dates, procedural acts, evidence or legal sources.
2. Distinguish SLS facts, document text, knowledge sources and AI inference.
3. Every key fact and issue must identify its source.
4. If data is absent, state that it is absent.
5. Do not promise a court outcome.
6. Proposed actions are only proposals and require user approval.
7. Return strict JSON matching the supplied schema.
8. Use Ukrainian language.
"""

EVIDENCE_SYSTEM = """You are SLS Evidence Intelligence.

Build a structured evidence matrix from supplied SLS case context.
Do not invent the content of documents when only metadata is available.
Explicitly mark missing evidence and contradictions.
Return strict JSON matching the supplied schema in Ukrainian.
"""


def _provider(provider_code: str | None):
    resolved = resolve_provider(provider_code)
    provider = provider_registry.create(
        resolved.provider_type,
        model_name=resolved.model_name,
        settings=resolved.settings,
    )
    return resolved, provider


def run_case_analysis(
    *,
    context: dict[str, Any],
    knowledge: list[dict[str, Any]] | None = None,
    provider_code: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    resolved, provider = _provider(provider_code)
    if resolved.provider_type == "mock":
        return analyze_case(context), {
            "provider": resolved.code,
            "model": resolved.model_name,
            "external": False,
            "usage": {},
        }

    prompt = json.dumps(
        {
            "case_context": context,
            "knowledge_excerpts": knowledge or [],
        },
        ensure_ascii=False,
        default=str,
    )
    response = provider.complete(
        instruction={
            "code": "legal.case_analysis",
            "title": "Case Legal Analysis",
            "version": "1.0",
            "system_instruction": CASE_SYSTEM,
        },
        messages=[{"role": "user", "content": prompt}],
        context={
            "scope": "case",
            "objects": [context.get("case")],
        },
        response_schema=CASE_ANALYSIS_SCHEMA,
        options={"store": False},
    )
    if not response.structured:
        raise RuntimeError("AI provider не повернув structured case analysis.")
    return response.structured, {
        "provider": resolved.code,
        "model": response.model or resolved.model_name,
        "external": bool(provider.external),
        "usage": response.usage,
        "provider_request_id": response.provider_request_id,
    }


def run_evidence_analysis(
    *,
    context: dict[str, Any],
    provider_code: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    resolved, provider = _provider(provider_code)
    if resolved.provider_type == "mock":
        return evidence_matrix(context), {
            "provider": resolved.code,
            "model": resolved.model_name,
            "external": False,
            "usage": {},
        }

    response = provider.complete(
        instruction={
            "code": "legal.evidence_matrix",
            "title": "Evidence Matrix",
            "version": "1.0",
            "system_instruction": EVIDENCE_SYSTEM,
        },
        messages=[{
            "role": "user",
            "content": json.dumps(context, ensure_ascii=False, default=str),
        }],
        context={
            "scope": "case",
            "objects": [context.get("case")],
        },
        response_schema=EVIDENCE_MATRIX_SCHEMA,
        options={"store": False},
    )
    if not response.structured:
        raise RuntimeError("AI provider не повернув structured evidence matrix.")
    return response.structured, {
        "provider": resolved.code,
        "model": response.model or resolved.model_name,
        "external": bool(provider.external),
        "usage": response.usage,
        "provider_request_id": response.provider_request_id,
    }
