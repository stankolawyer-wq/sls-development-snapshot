from __future__ import annotations

from typing import Any

from django.db import transaction

from sls_ai_core.models import (
    AIActionProposal,
    AILegalAnalysis,
    AIKnowledgeChunk,
)

from .analyzer import run_case_analysis, run_evidence_analysis
from .context_service import build_case_legal_context
from .knowledge import retrieve_chunks


class LegalIntelligencePipeline:
    @transaction.atomic
    def analyze_case(
        self,
        *,
        user,
        case_id: Any,
        provider_code: str = "mock",
        query: str = "",
    ) -> AILegalAnalysis:
        context = build_case_legal_context(case_id)
        knowledge = retrieve_chunks(
            query or str(context.get("case", {}).get("_label", "")),
            AIKnowledgeChunk.objects.filter(is_active=True),
            limit=8,
        )
        result, meta = run_case_analysis(
            context=context,
            knowledge=knowledge,
            provider_code=provider_code,
        )

        analysis = AILegalAnalysis.objects.create(
            user=user,
            case_object_id=str(case_id),
            analysis_type=AILegalAnalysis.TYPE_CASE,
            provider_code=meta.get("provider", provider_code),
            model_name=meta.get("model", ""),
            status=AILegalAnalysis.STATUS_READY,
            context_json=context,
            knowledge_json=knowledge,
            result_json=result,
            usage_json=meta.get("usage") or {},
        )

        for action in result.get("next_actions") or []:
            if not action.get("requires_approval"):
                continue
            AIActionProposal.objects.create(
                request_id=None,
                legal_analysis=analysis,
                tool_code=action.get("tool_code") or "legal.noop",
                title=action.get("title") or "AI-пропозиція",
                description=action.get("reason") or "",
                payload=action.get("payload") or {},
                preview_payload={
                    "priority": action.get("priority"),
                    "reason": action.get("reason"),
                },
            )
        return analysis

    @transaction.atomic
    def analyze_evidence(
        self,
        *,
        user,
        case_id: Any,
        provider_code: str = "mock",
    ) -> AILegalAnalysis:
        context = build_case_legal_context(case_id)
        result, meta = run_evidence_analysis(
            context=context,
            provider_code=provider_code,
        )
        return AILegalAnalysis.objects.create(
            user=user,
            case_object_id=str(case_id),
            analysis_type=AILegalAnalysis.TYPE_EVIDENCE,
            provider_code=meta.get("provider", provider_code),
            model_name=meta.get("model", ""),
            status=AILegalAnalysis.STATUS_READY,
            context_json=context,
            result_json=result,
            usage_json=meta.get("usage") or {},
        )


legal_intelligence_pipeline = LegalIntelligencePipeline()
