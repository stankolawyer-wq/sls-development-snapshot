"""JSON/multipart API for Enterprise Scenario Wizard, Sprint 5.5B Stage 2.2D."""
from __future__ import annotations
import json
from django.contrib.auth.decorators import user_passes_test
from django.http import Http404, JsonResponse
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from .scenario_repository import scenario_repository
from .scenario_engine import ScenarioError
from .mapping_engine import mapping_plan_json
from .wizard_serializer import serialize_wizard_payload, wizard_state
from .wizard_validation import validate_wizard_definition
from .enterprise_validation import validate_enterprise_scenario
from .wizard_session import set_wizard_session, clear_wizard_session
from .context_provider import get_source, search_sources
from .preview_context import build_preview_context
from .preview_docx import PreviewDocxError, generate_preview_docx
from .readiness_gate import build_readiness_report
from .platform_diagnostics import build_platform_diagnostics

def _access(user): return bool(user.is_authenticated and (user.is_staff or user.is_superuser))
required=user_passes_test(_access,login_url="/admin/login/")
def _json(request):
    try:return json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError,json.JSONDecodeError) as exc: raise ScenarioError("Некоректний JSON запиту") from exc
def _load(code):
    try:return scenario_repository.load(code)
    except KeyError as exc: raise Http404("Сценарій не знайдено") from exc
def _bundle(definition):
    report=scenario_repository.marker_report(definition); plan=mapping_plan_json(report.get("docx_markers") or report.get("markers") or [],definition,include_suggestions=True)
    return wizard_state(definition,plan,report)

@required
@require_GET
def wizard_bootstrap(request):
    code=(request.GET.get("scenario") or "").strip()
    if code: state=_bundle(_load(code))
    else: state={"code":"","document":{"title":"","category":"Інше","version":"1.0","template":"","status":"draft","description":""},"sources":{"allowed":["case"],"priority":["case","manual"],"required":False,"allow_manual":True},"groups":[],"mappings":[],"marker_report":{},"mapping_plan":{"entries":[],"issues":[],"summary":{}}}
    return JsonResponse({"ok":True,"state":state,"scenarios":scenario_repository.list_manifest()},json_dumps_params={"ensure_ascii":False})

@required
@require_POST
def wizard_validate(request):
    payload=_json(request); old=(payload.get("old_code") or "").strip(); base=_load(old) if old else None
    definition=serialize_wizard_payload(payload.get("state") or payload,base=base); report=scenario_repository.marker_report(definition)
    result=validate_wizard_definition(definition,report,final=bool(payload.get("final")))
    return JsonResponse({"ok":True,"definition":definition,"validation":result},json_dumps_params={"ensure_ascii":False})

@required
@require_POST
def wizard_save_draft(request):
    payload=_json(request); old=(payload.get("old_code") or "").strip(); base=_load(old) if old else None
    definition=serialize_wizard_payload(payload.get("state") or payload,base=base); definition.setdefault("document",{})["status"]="draft"
    path=scenario_repository.save_draft(definition,old_code=old); saved=_load(definition["code"]); set_wizard_session(request,{"code":definition["code"]})
    return JsonResponse({"ok":True,"message":"Чернетку збережено.","path":str(path),"state":_bundle(saved)},json_dumps_params={"ensure_ascii":False})

@required
@require_POST
def wizard_save(request):
    payload=_json(request); old=(payload.get("old_code") or "").strip(); base=_load(old) if old else None
    definition=serialize_wizard_payload(payload.get("state") or payload,base=base); definition.setdefault("document",{})["status"]=(definition.get("document",{}).get("status") or "active")
    report=scenario_repository.marker_report(definition); validation=validate_wizard_definition(definition,report,final=True)
    if not validation["valid"]: return JsonResponse({"ok":False,"message":"Фінальне збереження заблоковано перевіркою.","validation":validation},status=400,json_dumps_params={"ensure_ascii":False})
    path=scenario_repository.save(definition,old_code=old); clear_wizard_session(request)
    return JsonResponse({"ok":True,"message":"Сценарій збережено.","path":str(path),"state":_bundle(_load(definition["code"])),"validation":validation},json_dumps_params={"ensure_ascii":False})

@required
@require_POST
def wizard_upload_template(request):
    upload=request.FILES.get("template"); code=(request.POST.get("code") or "").strip()
    if not upload:return JsonResponse({"ok":False,"message":"DOCX-файл не передано."},status=400)
    try: value=scenario_repository.save_uploaded_template(upload,code,upload.name)
    except Exception as exc:return JsonResponse({"ok":False,"message":str(exc)},status=400,json_dumps_params={"ensure_ascii":False})
    return JsonResponse({"ok":True,"template":value,"message":"DOCX-шаблон завантажено."},json_dumps_params={"ensure_ascii":False})
@required
@require_GET
def wizard_validation_report(request):
    """Return a full Stage 2.3A report for one persisted scenario."""
    code=(request.GET.get("scenario") or "").strip()
    mode=(request.GET.get("mode") or "draft").strip().lower()
    if not code:
        return JsonResponse({"ok":False,"message":"Код сценарію не передано."},status=400,json_dumps_params={"ensure_ascii":False})
    if mode not in {"draft","preview","generation"}:
        return JsonResponse({"ok":False,"message":"Некоректний режим валідації."},status=400,json_dumps_params={"ensure_ascii":False})
    definition=_load(code)
    report=scenario_repository.marker_report(definition)
    validation=validate_enterprise_scenario(definition,report,mode=mode)
    return JsonResponse({"ok":True,"scenario":code,"validation":validation},json_dumps_params={"ensure_ascii":False})

@required
@require_http_methods(["GET", "POST"])
def wizard_preview_context(request):
    """Return resolved canonical context without generating a DOCX file."""
    if request.method == "POST":
        payload = _json(request)
        code = str(payload.get("scenario") or payload.get("old_code") or "").strip()
        state = payload.get("state")
        if state:
            base = _load(code) if code else None
            definition = serialize_wizard_payload(state, base=base)
        elif code:
            definition = _load(code)
        else:
            return JsonResponse(
                {"ok": False, "message": "Не передано сценарій або стан Wizard."},
                status=400,
                json_dumps_params={"ensure_ascii": False},
            )
        object_type = str(payload.get("object_type") or "").strip()
        object_id = payload.get("object_id")
        manual_data = payload.get("manual_data") or {}
    else:
        code = (request.GET.get("scenario") or "").strip()
        if not code:
            return JsonResponse(
                {"ok": False, "message": "Код сценарію не передано."},
                status=400,
                json_dumps_params={"ensure_ascii": False},
            )
        definition = _load(code)
        object_type = (request.GET.get("object_type") or "").strip()
        object_id = request.GET.get("object_id")
        manual_data = {}

    source_obj = None
    if object_type or object_id:
        if not object_type or not object_id:
            return JsonResponse(
                {"ok": False, "message": "Для джерела потрібно передати object_type та object_id."},
                status=400,
                json_dumps_params={"ensure_ascii": False},
            )
        source_obj = get_source(object_type, object_id)
        if source_obj is None:
            return JsonResponse(
                {"ok": False, "message": "Вибране джерело SLS не знайдено."},
                status=404,
                json_dumps_params={"ensure_ascii": False},
            )

    marker_report = scenario_repository.marker_report(definition)
    preview = build_preview_context(
        definition,
        marker_report,
        object_type=object_type,
        source_obj=source_obj,
        manual_data=manual_data,
    )
    return JsonResponse(
        {"ok": True, "preview": preview},
        json_dumps_params={"ensure_ascii": False},
    )

@required
@require_GET
def wizard_source_search(request):
    """Search selectable SLS sources for Enterprise Preview."""
    object_type = (request.GET.get("object_type") or "").strip()
    query = (request.GET.get("q") or "").strip()
    allowed = {"case", "client", "contract", "service"}
    if object_type not in allowed:
        return JsonResponse(
            {"ok": False, "message": "Некоректний тип джерела."},
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )
    try:
        limit = min(max(int(request.GET.get("limit") or 30), 1), 100)
    except (TypeError, ValueError):
        limit = 30

    items = search_sources(object_type, query, limit=limit)
    results = [
        {
            "object_type": object_type,
            "object_id": str(item.get("object_id") or ""),
            "label": str(item.get("label") or ""),
        }
        for item in items
        if item.get("object_id") not in (None, "")
    ]
    return JsonResponse(
        {"ok": True, "object_type": object_type, "query": query, "results": results},
        json_dumps_params={"ensure_ascii": False},
    )

@required
@require_POST
def wizard_preview_docx(request):
    """Generate a temporary DOCX preview through the canonical SLS renderer."""
    payload = _json(request)
    code = str(payload.get("scenario") or payload.get("old_code") or "").strip()
    if not code:
        return JsonResponse(
            {
                "ok": False,
                "message": "Спочатку збережіть сценарій як чернетку.",
            },
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )

    # DOCX rendering uses a persisted scenario definition as the canonical
    # contract. Unsaved Wizard changes must first be saved as draft.
    definition = _load(code)
    object_type = str(payload.get("object_type") or "").strip()
    object_id = payload.get("object_id")
    manual_data = payload.get("manual_data") or {}

    if not object_type or not object_id:
        return JsonResponse(
            {
                "ok": False,
                "message": "Для DOCX Preview потрібно обрати джерело SLS.",
            },
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )

    source_obj = get_source(object_type, object_id)
    if source_obj is None:
        return JsonResponse(
            {"ok": False, "message": "Вибране джерело SLS не знайдено."},
            status=404,
            json_dumps_params={"ensure_ascii": False},
        )

    marker_report = scenario_repository.marker_report(definition)
    preview = build_preview_context(
        definition,
        marker_report,
        object_type=object_type,
        source_obj=source_obj,
        manual_data=manual_data,
    )

    try:
        document = generate_preview_docx(
            code,
            preview,
            object_type=object_type,
            source_obj=source_obj,
            manual_data=manual_data,
            return_url=str(payload.get("return_url") or ""),
        )
    except PreviewDocxError as exc:
        return JsonResponse(
            {
                "ok": False,
                "message": str(exc),
                "preview": preview,
            },
            status=400,
            json_dumps_params={"ensure_ascii": False},
        )
    except Exception as exc:
        return JsonResponse(
            {
                "ok": False,
                "message": f"Не вдалося створити DOCX Preview: {exc}",
            },
            status=500,
            json_dumps_params={"ensure_ascii": False},
        )

    return JsonResponse(
        {
            "ok": True,
            "message": "DOCX Preview створено.",
            "preview": preview,
            "document": document,
        },
        json_dumps_params={"ensure_ascii": False},
    )

@required
@require_http_methods(["GET", "POST"])
def wizard_readiness_report(request):
    """Return the final Sprint 5.5B integration readiness report."""
    if request.method == "POST":
        payload = _json(request)
        code = str(payload.get("scenario") or payload.get("old_code") or "").strip()
        state = payload.get("state")
        if state:
            base = _load(code) if code else None
            definition = serialize_wizard_payload(state, base=base)
        elif code:
            definition = _load(code)
        else:
            return JsonResponse(
                {"ok": False, "message": "Не передано сценарій або стан Wizard."},
                status=400,
                json_dumps_params={"ensure_ascii": False},
            )
        object_type = str(payload.get("object_type") or "").strip()
        object_id = payload.get("object_id")
        manual_data = payload.get("manual_data") or {}
    else:
        code = (request.GET.get("scenario") or "").strip()
        if not code:
            return JsonResponse(
                {"ok": False, "message": "Код сценарію не передано."},
                status=400,
                json_dumps_params={"ensure_ascii": False},
            )
        definition = _load(code)
        object_type = (request.GET.get("object_type") or "").strip()
        object_id = request.GET.get("object_id")
        manual_data = {}

    source_obj = None
    if object_type or object_id:
        if not object_type or not object_id:
            return JsonResponse(
                {
                    "ok": False,
                    "message": "Для Preview readiness потрібно передати object_type та object_id.",
                },
                status=400,
                json_dumps_params={"ensure_ascii": False},
            )
        source_obj = get_source(object_type, object_id)
        if source_obj is None:
            return JsonResponse(
                {"ok": False, "message": "Вибране джерело SLS не знайдено."},
                status=404,
                json_dumps_params={"ensure_ascii": False},
            )

    marker_report = scenario_repository.marker_report(definition)
    readiness = build_readiness_report(
        definition,
        marker_report,
        object_type=object_type,
        source_obj=source_obj,
        manual_data=manual_data,
    )
    return JsonResponse(
        {"ok": True, "readiness": readiness},
        json_dumps_params={"ensure_ascii": False},
    )

@required
@require_GET
def wizard_platform_diagnostics(request):
    """Return the platform-wide Sprint 5.5B acceptance report."""
    report = build_platform_diagnostics()
    return JsonResponse(
        {"ok": True, "diagnostics": report},
        json_dumps_params={"ensure_ascii": False},
    )

