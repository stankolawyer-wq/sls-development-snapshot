from __future__ import annotations

import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_POST

from sls_ai_core.instructions.registry import instruction_registry
from sls_ai_core.models import (
    AIProviderProfile,
    AIRequest,
    AIWorkspaceMessage,
    AIWorkspaceSession,
)
from sls_ai_core.permissions import ai_user_required, user_can_admin_ai
from sls_ai_core.services.gateway import AIGatewayError, ai_gateway

from .context_search import search_context


def _providers() -> list[dict]:
    profiles = list(
        AIProviderProfile.objects.filter(enabled=True).order_by(
            "-is_default", "title"
        )
    )
    result = [{
        "code": "mock",
        "title": "Mock — локальний безпечний режим",
        "provider_type": "mock",
        "model": "mock-enterprise-1.0",
        "external": False,
    }]
    for item in profiles:
        if item.code == "mock":
            continue
        result.append({
            "code": item.code,
            "title": item.title,
            "provider_type": item.provider_type,
            "model": item.model_name,
            "external": item.provider_type != "mock",
        })
    return result


@ai_user_required
def workspace(request):
    instruction_registry.autodiscover_defaults()
    sessions = AIWorkspaceSession.objects.filter(
        user=request.user,
        is_archived=False,
    )[:30]
    recent_requests = AIRequest.objects.filter(
        user=request.user,
    )[:15]
    providers = _providers()
    selected_provider = next(
        (
            item for item in providers
            if item["code"] != "mock"
        ),
        providers[0],
    )
    return render(
        request,
        "sls_ai_core/workspace_final.html",
        {
            "sessions": sessions,
            "recent_requests": recent_requests,
            "providers": providers,
            "selected_provider": selected_provider,
            "provider_health": ai_gateway.health(
                selected_provider["code"]
            ),
            "is_ai_admin": user_can_admin_ai(request.user),
        },
    )


@ai_user_required
@require_GET
def api_context_search(request):
    scope = str(request.GET.get("scope") or "").strip()
    query = str(request.GET.get("q") or "").strip()
    if scope == "none":
        return JsonResponse({"ok": True, "results": []})
    if scope not in {
        "case", "client", "document", "contract", "service"
    }:
        return JsonResponse(
            {"ok": False, "message": "Непідтримуваний контекст."},
            status=400,
        )
    return JsonResponse(
        {
            "ok": True,
            "results": search_context(
                scope=scope,
                query=query,
                limit=20,
            ),
        },
        json_dumps_params={"ensure_ascii": False},
    )


@ai_user_required
@require_GET
def api_session(request, session_id):
    session = get_object_or_404(
        AIWorkspaceSession,
        pk=session_id,
        user=request.user,
    )
    return JsonResponse(
        {
            "ok": True,
            "session": {
                "id": str(session.pk),
                "title": session.title,
                "context_scope": session.context_scope,
                "context_objects": session.context_objects,
                "messages": [
                    {
                        "role": item.role,
                        "content": item.content,
                        "created_at": item.created_at.isoformat(),
                    }
                    for item in session.messages.all()
                ],
            },
        },
        json_dumps_params={"ensure_ascii": False},
    )


@ai_user_required
@require_GET
def api_provider_health(request):
    code = str(request.GET.get("provider") or "mock")
    try:
        health = ai_gateway.health(code)
    except Exception as exc:
        return JsonResponse(
            {
                "ok": False,
                "provider": code,
                "message": str(exc),
            },
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )
    return JsonResponse(
        {"ok": bool(health.get("ok")), "health": health},
        json_dumps_params={"ensure_ascii": False},
    )


@ai_user_required
@require_POST
def api_run(request):
    try:
        payload = json.loads(
            request.body.decode("utf-8") or "{}"
        )
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse(
            {"ok": False, "message": "Некоректний JSON."},
            status=400,
        )

    prompt = str(payload.get("prompt") or "").strip()
    if not prompt:
        return JsonResponse(
            {"ok": False, "message": "Введіть запит."},
            status=400,
        )

    provider_code = str(
        payload.get("provider_code") or "mock"
    ).strip()
    scope = str(
        payload.get("context_scope") or "none"
    ).strip()
    context_object = payload.get("context_object") or {}
    object_id = context_object.get("id")
    object_ids = (
        [object_id]
        if scope != "none" and object_id not in (None, "")
        else []
    )
    external_confirmed = bool(
        payload.get("external_transfer_confirmed")
    )

    profile = AIProviderProfile.objects.filter(
        code=provider_code,
        enabled=True,
    ).first()
    external = (
        provider_code != "mock"
        and (
            profile is None
            or profile.provider_type != "mock"
        )
    )
    if external and not external_confirmed:
        return JsonResponse(
            {
                "ok": False,
                "code": "external_transfer_not_confirmed",
                "message": (
                    "Підтвердьте передачу запиту та обраного "
                    "контексту зовнішньому AI provider."
                ),
            },
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )

    session_id = payload.get("session_id")
    if session_id:
        session = get_object_or_404(
            AIWorkspaceSession,
            pk=session_id,
            user=request.user,
        )
        session.context_scope = scope
        session.context_objects = (
            [context_object] if object_ids else []
        )
        session.save(
            update_fields=(
                "context_scope",
                "context_objects",
                "updated_at",
            )
        )
    else:
        session = AIWorkspaceSession.objects.create(
            user=request.user,
            title=prompt[:100],
            context_scope=scope,
            context_objects=(
                [context_object] if object_ids else []
            ),
        )

    history = list(
        session.messages.order_by("-created_at")[:12]
    )
    history.reverse()
    messages = [
        {"role": item.role, "content": item.content}
        for item in history
        if item.role in {"user", "assistant"}
    ]
    messages.append({"role": "user", "content": prompt})

    AIWorkspaceMessage.objects.create(
        session=session,
        role=AIWorkspaceMessage.ROLE_USER,
        content=prompt,
    )

    try:
        result = ai_gateway.run(
            user=request.user,
            feature_code="workspace.assistant",
            instruction_code="workspace.assistant",
            messages=messages,
            context_scope=scope,
            context_object_ids=object_ids,
            context_extra={
                "selected_context_label": (
                    context_object.get("label") if object_ids else ""
                ),
            },
            provider_code=provider_code,
            external_transfer_confirmed=external_confirmed,
            contains_personal_data=bool(object_ids),
            options={"max_output_tokens": 3000},
        )
    except AIGatewayError as exc:
        return JsonResponse(
            {
                "ok": False,
                "message": str(exc),
                "code": exc.code,
                "request_id": (
                    str(exc.request.pk) if exc.request else None
                ),
            },
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )

    AIWorkspaceMessage.objects.create(
        session=session,
        role=AIWorkspaceMessage.ROLE_ASSISTANT,
        content=result.content,
        structured_payload=result.structured,
        request=result.request,
    )

    return JsonResponse(
        {
            "ok": True,
            "session_id": str(session.pk),
            "request_id": str(result.request.pk),
            "content": result.content,
            "structured": result.structured,
            "usage": result.usage,
            "provider": result.provider,
            "model": result.model,
            "context": (
                context_object if object_ids else None
            ),
        },
        json_dumps_params={"ensure_ascii": False},
    )
