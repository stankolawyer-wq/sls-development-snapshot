from __future__ import annotations

import json
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .scenario_designer import ScenarioError, build_definition
from .scenario_repository import scenario_repository
from .scenario_engine import SUPPORTED_FIELD_TYPES, validate_scenario
from .mapping_engine import mapping_plan_json


def _designer_access(user) -> bool:
    return bool(user.is_authenticated and (user.is_staff or user.is_superuser))


designer_required = user_passes_test(_designer_access, login_url="/admin/login/")


def _defaults() -> dict:
    return {
        "code": "",
        "schema": "1.0",
        "document": {
            "id": "", "title": "", "category": "Інше", "description": "",
            "version": "1.0", "template": "", "output_title": "", "language": "uk",
            "jurisdiction": "UA", "status": "draft", "author": "Адвокатське бюро Юрія Станька", "tags": [],
        },
        "sources": {"allowed": ["case"], "required": True, "priority": ["case", "manual"], "allow_manual": True},
        "groups": [{"key": "main", "title": "1. Дані документа", "description": "", "fields": []}],
        "render": {"computed": [], "scalars": {}, "blocks": [], "conditionals": []},
        "validation": {"rules": []},
        "ui": {"menu_title": "", "submit_label": "Згенерувати фінальний DOCX", "show_metadata": False, "show_source_summary": True},
        "output": {"formats": ["docx", "pdf"], "primary": "docx", "auto_pdf": True, "viewer": True, "print": True, "download_docx": True, "download_pdf": True, "open_after_generate": True},
        "storage": {"strategy": "source_generated_documents", "folder_name": "13_Згенеровані документи", "service_subfolder": "Складений документ/13_Згенеровані документи", "client_subfolder": "Документи клієнта/13_Згенеровані документи", "fallback_folder": "generated_documents", "preview_subfolder": "_preview", "overwrite": False},
        "workflow": {"actions": ["preview", "save_docx"], "default_action": "save_docx", "require_validation": True, "confirm_before_save": False, "archive_after_save": False},
        "permissions": {"roles": [], "actions": {}, "deny_by_default": False},
        "history": {"enabled": True, "save_versions": True, "audit": True, "retain": 0},
        "ai": {"enabled": False, "summary": False, "suggestions": False, "required_documents_check": False, "legal_review": False, "risk_check": False},
    }


@designer_required
def designer_home(request):
    return render(request, "sls_document_engine/designer_list.html", {"items": scenario_repository.list_manifest()})


@designer_required
def designer_create(request):
    return _designer_edit(request, "")


@designer_required
def designer_edit(request, scenario_code: str):
    return _designer_edit(request, scenario_code)


def _designer_edit(request, scenario_code: str):
    existing = None
    if scenario_code:
        try:
            existing = scenario_repository.load(scenario_code)
        except KeyError:
            raise Http404("Сценарій не знайдено")
    definition = existing or _defaults()

    if request.method == "POST":
        try:
            mutable = request.POST.copy()
            uploaded = request.FILES.get("template_upload")
            if uploaded:
                code_for_upload = mutable.get("code") or scenario_code
                mutable["template"] = scenario_repository.save_uploaded_template(uploaded, code_for_upload, uploaded.name)
            definition = build_definition(mutable, base=existing)
            action = request.POST.get("designer_action") or "save"
            issues = validate_scenario(definition)
            errors = [i for i in issues if i.level == "error"]
            if errors:
                raise ScenarioError("; ".join(f"{i.path}: {i.message}" for i in errors))
            report = scenario_repository.marker_report(definition)
            if action == "validate":
                messages.success(request, "Сценарій валідний. Перевірте звіт нижче.")
                return render(request, "sls_document_engine/designer_form.html", _context(definition, scenario_code, issues, report))
            path = scenario_repository.save(definition, old_code=scenario_code)
            messages.success(request, f"Сценарій збережено: {path}")
            return redirect("sls_document_engine:designer_edit", scenario_code=definition["code"])
        except Exception as exc:
            messages.error(request, str(exc))
            try:
                definition = build_definition(request.POST, base=existing)
            except Exception:
                definition = existing or _defaults()

    return render(request, "sls_document_engine/designer_form.html", _context(definition, scenario_code))


def _mapping_plan(definition: dict, report: dict | None = None) -> dict:
    marker_report = report or scenario_repository.marker_report(definition)
    markers = marker_report.get("docx_markers") or marker_report.get("markers") or []
    return mapping_plan_json(markers, definition, include_suggestions=True)


def _context(definition: dict, scenario_code: str = "", issues=None, report=None) -> dict:
    marker_report = report or scenario_repository.marker_report(definition)
    mapping_plan = _mapping_plan(definition, marker_report)
    return {
        "definition": definition,
        "definition_json": json.dumps(definition, ensure_ascii=False),
        "scenario_code": scenario_code,
        "field_types_json": json.dumps(sorted(SUPPORTED_FIELD_TYPES), ensure_ascii=False),
        "issues": issues or [],
        "marker_report": marker_report,
        "mapping_plan": mapping_plan,
        "mapping_plan_json": json.dumps(mapping_plan, ensure_ascii=False),
        "scenario_path": str(scenario_repository.find_path(scenario_code) or "") if scenario_code else "",
        "versions": scenario_repository.list_versions(scenario_code) if scenario_code else [],
    }


@designer_required
@require_POST
def designer_duplicate(request, scenario_code: str):
    try:
        new_code = request.POST.get("new_code", "")
        new_title = request.POST.get("new_title", "")
        scenario_repository.duplicate(scenario_code, new_code, new_title)
        messages.success(request, "Копію сценарію створено.")
        return redirect("sls_document_engine:designer_edit", scenario_code=new_code)
    except Exception as exc:
        messages.error(request, str(exc))
        return redirect("sls_document_engine:designer_edit", scenario_code=scenario_code)


@designer_required
@require_POST
def designer_delete(request, scenario_code: str):
    try:
        scenario_repository.delete(scenario_code)
        messages.success(request, "Сценарій видалено. Резервну копію збережено в історії Designer.")
        return redirect("sls_document_engine:designer_home")
    except Exception as exc:
        messages.error(request, str(exc))
        return redirect("sls_document_engine:designer_edit", scenario_code=scenario_code)


@designer_required
@require_POST
def designer_restore(request, scenario_code: str, version_id: str):
    try:
        scenario_repository.restore(scenario_code, version_id)
        messages.success(request, "Версію сценарію відновлено.")
    except Exception as exc:
        messages.error(request, str(exc))
    return redirect("sls_document_engine:designer_edit", scenario_code=scenario_code)


@designer_required
def designer_export(request, scenario_code: str):
    try:
        definition = scenario_repository.load(scenario_code)
    except KeyError:
        raise Http404("Сценарій не знайдено")
    payload = json.dumps(definition, ensure_ascii=False, indent=2).encode("utf-8")
    return FileResponse(BytesIO(payload), as_attachment=True, filename=f"{scenario_code}.json", content_type="application/json")


@designer_required
def designer_scan_template(request, scenario_code: str):
    try:
        definition = scenario_repository.load(scenario_code)
    except KeyError:
        raise Http404("Сценарій не знайдено")
    report = scenario_repository.marker_report(definition)
    payload = dict(report)
    payload["mapping_plan"] = _mapping_plan(definition, report)
    return JsonResponse(payload, json_dumps_params={"ensure_ascii": False})


@designer_required
def designer_mapping_plan(request, scenario_code: str):
    """Read-only Mapping Plan API for Designer and Enterprise Wizard."""
    try:
        definition = scenario_repository.load(scenario_code)
    except KeyError:
        raise Http404("Сценарій не знайдено")
    report = scenario_repository.marker_report(definition)
    return JsonResponse({
        "scenario": {
            "code": definition.get("code", scenario_code),
            "title": (definition.get("document", {}) or {}).get("title", scenario_code),
        },
        "marker_report": report,
        "mapping_plan": _mapping_plan(definition, report),
    }, json_dumps_params={"ensure_ascii": False})


@designer_required
def scenario_wizard_prototype(request):
    """Stage 2.2D: editable Enterprise Wizard shell backed by Wizard API."""
    requested_code = (request.GET.get("scenario") or "").strip()
    items = scenario_repository.list_manifest()
    selected = None
    initial_payload: dict = {}
    if requested_code:
        try:
            definition = scenario_repository.load(requested_code)
            report = scenario_repository.marker_report(definition)
            selected = {
                "code": requested_code,
                "title": (definition.get("document", {}) or {}).get("title", requested_code),
            }
            initial_payload = {
                "scenario": selected,
                "marker_report": report,
                "mapping_plan": _mapping_plan(definition, report),
            }
        except KeyError:
            messages.warning(request, "Обраний сценарій не знайдено.")
    return render(request, "sls_document_engine/scenario_wizard_prototype.html", {
        "scenario_items": items,
        "selected_scenario": selected,
        "wizard_initial_json": json.dumps(initial_payload, ensure_ascii=False),
        "wizard_api_urls": {
            "bootstrap": "wizard_bootstrap", "validate": "wizard_validate",
            "save_draft": "wizard_save_draft", "save": "wizard_save",
            "upload_template": "wizard_upload_template",
        },
    })
