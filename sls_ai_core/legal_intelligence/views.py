from __future__ import annotations

import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_POST

from sls_ai_core.models import (
    AIActionProposal,
    AIKnowledgeChunk,
    AILegalAnalysis,
)
from sls_ai_core.permissions import ai_user_required
from sls_ai_core.services.approval import (
    approve_proposal,
    execute_approved_proposal,
    reject_proposal,
)

from .context_service import search_cases
from .pipeline import legal_intelligence_pipeline


@ai_user_required
def legal_workspace(request):
    analyses = AILegalAnalysis.objects.filter(user=request.user)[:25]
    return render(
        request,
        "sls_ai_core/legal_workspace.html",
        {"analyses": analyses},
    )


@ai_user_required
@require_GET
def api_case_search(request):
    return JsonResponse(
        {
            "ok": True,
            "results": search_cases(request.GET.get("q", "")),
        },
        json_dumps_params={"ensure_ascii": False},
    )


@ai_user_required
@require_POST
def api_analyze_case(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except Exception:
        return JsonResponse(
            {"ok": False, "message": "Некоректний JSON."},
            status=400,
        )

    case_id = payload.get("case_id")
    provider = str(payload.get("provider") or "mock")
    if not case_id:
        return JsonResponse(
            {"ok": False, "message": "Оберіть судову справу."},
            status=400,
        )

    try:
        item = legal_intelligence_pipeline.analyze_case(
            user=request.user,
            case_id=case_id,
            provider_code=provider,
            query=str(payload.get("query") or ""),
        )
    except Exception as exc:
        return JsonResponse(
            {"ok": False, "message": str(exc)},
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )

    return JsonResponse(
        {
            "ok": True,
            "analysis_id": str(item.pk),
            "detail_url": f"/ai/legal/analyses/{item.pk}/",
        },
        json_dumps_params={"ensure_ascii": False},
    )


@ai_user_required
@require_POST
def api_analyze_evidence(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except Exception:
        payload = {}

    case_id = payload.get("case_id")
    provider = str(payload.get("provider") or "mock")
    if not case_id:
        return JsonResponse(
            {"ok": False, "message": "Оберіть судову справу."},
            status=400,
        )
    try:
        item = legal_intelligence_pipeline.analyze_evidence(
            user=request.user,
            case_id=case_id,
            provider_code=provider,
        )
    except Exception as exc:
        return JsonResponse(
            {"ok": False, "message": str(exc)},
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )
    return JsonResponse(
        {
            "ok": True,
            "analysis_id": str(item.pk),
            "detail_url": f"/ai/legal/analyses/{item.pk}/",
        }
    )


@ai_user_required
def legal_analysis_detail(request, analysis_id):
    item = get_object_or_404(
        AILegalAnalysis,
        pk=analysis_id,
        user=request.user,
    )
    proposals = item.action_proposals.all()
    return render(
        request,
        "sls_ai_core/legal_analysis_detail.html",
        {
            "item": item,
            "result": item.result_json or {},
            "proposals": proposals,
        },
    )


@ai_user_required
@require_POST
def legal_proposal_approve(request, proposal_id):
    proposal = get_object_or_404(
        AIActionProposal,
        pk=proposal_id,
        legal_analysis__user=request.user,
    )
    approve_proposal(proposal, user=request.user)
    return JsonResponse({"ok": True, "status": proposal.status})


@ai_user_required
@require_POST
def legal_proposal_reject(request, proposal_id):
    proposal = get_object_or_404(
        AIActionProposal,
        pk=proposal_id,
        legal_analysis__user=request.user,
    )
    reject_proposal(proposal, user=request.user)
    return JsonResponse({"ok": True, "status": proposal.status})


@ai_user_required
@require_POST
def legal_proposal_execute(request, proposal_id):
    proposal = get_object_or_404(
        AIActionProposal,
        pk=proposal_id,
        legal_analysis__user=request.user,
    )
    execute_approved_proposal(proposal)
    return JsonResponse(
        {
            "ok": True,
            "status": proposal.status,
            "result": proposal.execution_result,
        },
        json_dumps_params={"ensure_ascii": False},
    )
