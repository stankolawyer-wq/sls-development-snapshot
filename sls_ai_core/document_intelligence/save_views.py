from __future__ import annotations

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from sls_ai_core.document_intelligence.canonical_save import (
    CanonicalScenarioSaveError,
    atomic_save_scenario,
)
from sls_ai_core.models import AIDocumentScenarioDraft
from sls_ai_core.permissions import ai_user_required


@ai_user_required
@require_POST
def save_ai_document_scenario(request, draft_id):
    draft = get_object_or_404(
        AIDocumentScenarioDraft,
        pk=draft_id,
        analysis__user=request.user,
    )

    if not draft.marked_template:
        return JsonResponse(
            {"ok": False, "message": "Відсутній marked DOCX."},
            status=400,
        )

    quality = draft.quality_json or {}
    if not quality.get("ready_for_draft"):
        return JsonResponse(
            {
                "ok": False,
                "message": "Сценарій не пройшов Quality Gate.",
                "blocking_issues": quality.get("blocking_issues", []),
            },
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )

    from sls_document_engine.scenario_repository import scenario_repository

    try:
        saved = atomic_save_scenario(
            repository=scenario_repository,
            marked_template_path=draft.marked_template.path,
            scenario_definition=draft.scenario_json,
            scenario_code=draft.scenario_code,
        )
    except Exception as exc:
        draft.status = "failed"
        draft.save(update_fields=("status", "updated_at"))
        return JsonResponse(
            {
                "ok": False,
                "message": f"Canonical save failed: {exc}",
            },
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )

    draft.status = "saved"
    draft.canonical_scenario_path = saved["scenario_path"]
    draft.save(
        update_fields=(
            "status",
            "canonical_scenario_path",
            "updated_at",
        )
    )

    edit_url = redirect(
        "sls_document_engine:documents_scenario_editor",
        scenario_code=saved["scenario_code"],
    ).url

    return JsonResponse(
        {
            "ok": True,
            "message": (
                "scenario.json і template.docx атомарно збережено "
                "у канонічній Document Platform."
            ),
            "scenario_code": saved["scenario_code"],
            "scenario_path": saved["scenario_path"],
            "template_path": saved["template_path"],
            "edit_url": edit_url,
        },
        json_dumps_params={"ensure_ascii": False},
    )
