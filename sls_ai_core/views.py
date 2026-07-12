from __future__ import annotations

import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .forms import AIWorkspacePromptForm
from .instructions.registry import instruction_registry
from .models import AIActionProposal, AIRequest, AIWorkspaceMessage, AIWorkspaceSession, AIDocumentAnalysis, AIDocumentScenarioDraft
from .permissions import ai_user_required, user_can_admin_ai
from .services.approval import approve_proposal, execute_approved_proposal, reject_proposal
from .services.gateway import AIGatewayError, ai_gateway
from .tools.registry import tool_registry
from .document_intelligence.pipeline import document_intelligence_pipeline
from .document_intelligence.document_platform_compat import save_to_document_platform
from sls_ai_core.document_intelligence.save_views import (
    save_ai_document_scenario,
)

@ai_user_required
def workspace(request):
    instruction_registry.autodiscover_defaults()
    sessions = AIWorkspaceSession.objects.filter(user=request.user, is_archived=False)[:20]
    recent_requests = AIRequest.objects.filter(user=request.user)[:12]
    return render(request, "sls_ai_core/workspace.html", {
        "form": AIWorkspacePromptForm(),
        "sessions": sessions,
        "recent_requests": recent_requests,
        "provider_health": ai_gateway.health(),
        "instructions": instruction_registry.all(),
        "is_ai_admin": user_can_admin_ai(request.user),
    })


@ai_user_required
@require_POST
def api_run(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"ok": False, "message": "Некоректний JSON."}, status=400)

    prompt = str(payload.get("prompt") or "").strip()
    if not prompt:
        return JsonResponse({"ok": False, "message": "Введіть запит."}, status=400)

    scope = str(payload.get("context_scope") or "none").strip()
    object_id = payload.get("context_object_id")
    object_ids = [object_id] if object_id not in (None, "") else []

    session_id = payload.get("session_id")
    if session_id:
        session = get_object_or_404(AIWorkspaceSession, pk=session_id, user=request.user)
    else:
        session = AIWorkspaceSession.objects.create(
            user=request.user,
            title=prompt[:100],
            context_scope=scope,
            context_objects=[{"id": object_id}] if object_ids else [],
        )

    AIWorkspaceMessage.objects.create(
        session=session,
        role=AIWorkspaceMessage.ROLE_USER,
        content=prompt,
    )

    try:
        result = ai_gateway.run(
            user=request.user,
            feature_code="foundation.workspace",
            instruction_code="foundation.echo",
            messages=[{"role": "user", "content": prompt}],
            context_scope=scope,
            context_object_ids=object_ids,
            external_transfer_confirmed=False,
            contains_personal_data=scope != "none",
        )
    except AIGatewayError as exc:
        return JsonResponse({
            "ok": False,
            "message": str(exc),
            "code": exc.code,
            "request_id": str(exc.request.pk) if exc.request else None,
        }, status=400, json_dumps_params={"ensure_ascii": False})

    AIWorkspaceMessage.objects.create(
        session=session,
        role=AIWorkspaceMessage.ROLE_ASSISTANT,
        content=result.content,
        structured_payload=result.structured,
        request=result.request,
    )
    session.save(update_fields=("updated_at",))

    return JsonResponse({
        "ok": True,
        "session_id": str(session.pk),
        "request_id": str(result.request.pk),
        "content": result.content,
        "structured": result.structured,
        "usage": result.usage,
        "provider": result.provider,
        "model": result.model,
    }, json_dumps_params={"ensure_ascii": False})


@ai_user_required
@require_GET
def api_health(request):
    instruction_registry.autodiscover_defaults()
    tool_registry.autodiscover_defaults()
    return JsonResponse({
        "ok": True,
        "core": "SLS AI Core Enterprise Foundation",
        "version": "1.0.0",
        "provider": ai_gateway.health(),
        "instructions": [item.as_dict() for item in instruction_registry.all()],
        "tools": [item.metadata() for item in tool_registry.all()],
    }, json_dumps_params={"ensure_ascii": False})


@ai_user_required
@require_GET
def api_request_detail(request, request_id):
    item = get_object_or_404(AIRequest, pk=request_id)
    if item.user_id != request.user.id and not user_can_admin_ai(request.user):
        return JsonResponse({"ok": False, "message": "Доступ заборонено."}, status=403)
    return JsonResponse({
        "ok": True,
        "request": {
            "id": str(item.pk),
            "feature_code": item.feature_code,
            "provider": item.provider_code,
            "model": item.model_name,
            "status": item.status,
            "context_scope": item.context_scope,
            "usage_total_units": item.usage_total_units,
            "error_message": item.error_message,
            "created_at": item.created_at.isoformat(),
            "completed_at": item.completed_at.isoformat() if item.completed_at else None,
            "output": item.output_payload,
        },
    }, json_dumps_params={"ensure_ascii": False})


@ai_user_required
@require_POST
def proposal_approve(request, proposal_id):
    proposal = get_object_or_404(AIActionProposal, pk=proposal_id)
    approve_proposal(proposal, user=request.user)
    return JsonResponse({"ok": True, "status": proposal.status})


@ai_user_required
@require_POST
def proposal_reject(request, proposal_id):
    proposal = get_object_or_404(AIActionProposal, pk=proposal_id)
    reject_proposal(proposal, user=request.user)
    return JsonResponse({"ok": True, "status": proposal.status})


@ai_user_required
@require_POST
def proposal_execute(request, proposal_id):
    proposal = get_object_or_404(AIActionProposal, pk=proposal_id)
    execute_approved_proposal(proposal)
    return JsonResponse({
        "ok": True,
        "status": proposal.status,
        "result": proposal.execution_result,
    }, json_dumps_params={"ensure_ascii": False})


@ai_user_required
def document_intelligence_home(request):
    return render(request,'sls_ai_core/document_intelligence_home.html',{'items':AIDocumentAnalysis.objects.filter(user=request.user)[:30]})
@ai_user_required
@require_POST
def document_intelligence_upload(request):
    upload=request.FILES.get('document');provider=str(request.POST.get('provider') or 'mock')
    if not upload or not upload.name.lower().endswith('.docx'):return JsonResponse({'ok':False,'message':'Оберіть DOCX-файл.'},status=400)
    item=AIDocumentAnalysis.objects.create(user=request.user,original_filename=upload.name,source_file=upload,status='analyzing',provider_code=provider)
    try:
        analysis=document_intelligence_pipeline.analyze(item.source_file.path,provider);item.source_sha256=analysis.get('_source',{}).get('sha256','');item.analysis_json=analysis;item.quality_json=analysis.get('_quality_audit',{});item.model_name=analysis.get('_provider',{}).get('model','');item.status='review';item.save()
    except Exception as exc:item.status='failed';item.error_message=str(exc);item.save();return JsonResponse({'ok':False,'message':str(exc)},status=400)
    return JsonResponse({'ok':True,'review_url':redirect('sls_ai_core:document_intelligence_review',analysis_id=item.pk).url})
@ai_user_required
def document_intelligence_review(request,analysis_id):
    item=get_object_or_404(AIDocumentAnalysis,pk=analysis_id,user=request.user);a=item.analysis_json or {};return render(request,'sls_ai_core/document_intelligence_review.html',{'item':item,'analysis':a,'variables':a.get('variables',[]),'quality':item.quality_json or {}})
@ai_user_required
@require_POST
def document_intelligence_build(request,analysis_id):
    import tempfile
    from pathlib import Path
    from django.core.files import File
    item=get_object_or_404(AIDocumentAnalysis,pk=analysis_id,user=request.user)
    try:payload=json.loads(request.body.decode() or '{}')
    except Exception:payload={}
    code=str(payload.get('code') or '').strip();title=str(payload.get('title') or '').strip();category=str(payload.get('category') or 'legal').strip();analysis=payload.get('analysis') or item.analysis_json
    if not code or not title:
        return JsonResponse({'ok':False,'message':'Вкажіть код і назву.'},status=400)

    pre_quality = document_intelligence_pipeline.quality_report(analysis)
    if not pre_quality.get('ready_for_draft'):
        return JsonResponse({
            'ok': False,
            'message': 'Draft scenario не створено: аналіз має blocking issues.',
            'quality': pre_quality,
            'blocking_issues': pre_quality.get('blocking_issues', []),
        }, status=400, json_dumps_params={'ensure_ascii': False})

    with tempfile.NamedTemporaryFile(suffix='.docx',delete=False) as tmp:
        dest=tmp.name
    try:
        result=document_intelligence_pipeline.build(item.source_file.path,dest,code,title,category,analysis);draft,_=AIDocumentScenarioDraft.objects.update_or_create(analysis=item,defaults={'scenario_code':result['scenario']['code'],'title':title,'category':category,'scenario_json':result['scenario'],'smart_form_json':result['smart_form'],'quality_json':result['quality'],'status':'draft'});stream=open(dest,'rb');draft.marked_template.save(f"{draft.scenario_code}_template.docx",File(stream),save=True);stream.close();item.status='ready';item.save(update_fields=('status','updated_at'));return JsonResponse({'ok':True,'draft_id':str(draft.pk),'quality':result['quality'],'save_url':redirect('sls_ai_core:document_intelligence_save',draft_id=draft.pk).url})
    finally:Path(dest).unlink(missing_ok=True)
@ai_user_required
@require_POST
def document_intelligence_save(request, draft_id):
    return save_ai_document_scenario(request, draft_id)