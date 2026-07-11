"""Final unified SLS Documents product surface."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .docx_marker_service import scan_docx_markers
from .platform_diagnostics import build_platform_diagnostics
from .scenario_engine import get_scenarios
from .scenario_repository import scenario_repository
from .context_provider import get_source
from .mapping_engine import mapping_plan_json
from .preview_context import build_preview_context


def _is_admin(user) -> bool:
    return bool(user.is_authenticated and (user.is_staff or user.is_superuser))


def _scenario_items() -> list[dict[str, Any]]:
    items = []
    for code, scenario in sorted(
        get_scenarios().items(),
        key=lambda row: str((row[1].get("document") or {}).get("title") or row[0]).lower(),
    ):
        document = scenario.get("document") or {}
        items.append({
            "code": code,
            "title": str(document.get("title") or code),
            "category": str(document.get("category") or "Інше"),
            "description": str(document.get("description") or ""),
            "status": str(document.get("status") or "active"),
            "template": str(document.get("template") or ""),
            "version": str(document.get("version") or "1.0"),
            "field_count": sum(len(group.get("fields") or []) for group in scenario.get("groups") or []),
        })
    return items


@login_required
def documents_home(request):
    items = _scenario_items()
    diagnostics = build_platform_diagnostics()
    return render(request, "sls_document_engine/documents_home.html", {
        "items": items,
        "diagnostics": diagnostics,
        "is_designer": _is_admin(request.user),
        "active_count": sum(1 for item in items if item["status"] != "archived"),
        "ready_count": diagnostics.get("summary", {}).get("ready_for_generation", 0),
    })


@login_required
def documents_create(request):
    query = request.GET.urlencode()
    url = redirect("sls_document_engine:workspace").url
    return redirect(url + ("?" + query if query else ""))


@login_required
def documents_library(request):
    return render(request, "sls_document_engine/documents_library.html", {
        "items": _scenario_items(),
        "is_designer": _is_admin(request.user),
    })


@login_required
def documents_generated(request):
    return render(request, "sls_document_engine/documents_generated.html")


@login_required
def documents_settings(request):
    if not _is_admin(request.user):
        return redirect("sls_document_engine:documents_home")
    return render(request, "sls_document_engine/documents_settings.html", {
        "diagnostics": build_platform_diagnostics(),
    })


builder_required = user_passes_test(_is_admin, login_url="/admin/login/")


def _marker_field(marker: str) -> dict[str, Any]:
    key = marker.strip()
    leaf = key.split(".")[-1].replace("_", " ").strip()
    label = leaf[:1].upper() + leaf[1:] if leaf else key
    source_prefixes = {"case", "client", "contract", "service", "court", "judge", "system", "bureau"}
    prefix = key.split(".", 1)[0]
    is_auto = prefix in source_prefixes
    return {
        "key": key.replace(".", "_"),
        "marker": "{{" + key + "}}",
        "label": label,
        "type": "textarea" if any(token in key for token in ("facts", "reason", "demands", "content", "description")) else "text",
        "required": not is_auto,
        "editable": True,
        "autofill": [key] if is_auto else [],
    }


@builder_required
def documents_builder(request):
    return render(request, "sls_document_engine/documents_builder.html")


@builder_required
@require_POST
def builder_analyze(request):
    upload = request.FILES.get("template")
    if not upload or not upload.name.lower().endswith(".docx"):
        return JsonResponse({"ok": False, "message": "Оберіть DOCX-файл."}, status=400)
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
        for chunk in upload.chunks():
            tmp.write(chunk)
        temp_path = Path(tmp.name)
    try:
        normalized = sorted(set(scan_docx_markers(temp_path)))
    finally:
        temp_path.unlink(missing_ok=True)
    return JsonResponse({
        "ok": True,
        "filename": upload.name,
        "markers": normalized,
        "marker_count": len(normalized),
        "suggested_fields": [_marker_field(marker) for marker in normalized],
        "mode": "markers_found" if normalized else "plain_docx",
        "message": (
            f"Знайдено {len(normalized)} маркерів. Smart Form і mapping підготовлено автоматично."
            if normalized
            else "У DOCX немає маркерів. Додайте {{ marker }} або підключіть AI provider."
        ),
    }, json_dumps_params={"ensure_ascii": False})


@builder_required
@require_POST
def builder_save(request):
    upload = request.FILES.get("template")
    code = str(request.POST.get("code") or "").strip()
    title = str(request.POST.get("title") or "").strip()
    category = str(request.POST.get("category") or "Інше").strip()
    if not upload or not upload.name.lower().endswith(".docx"):
        return JsonResponse({"ok": False, "message": "Оберіть DOCX-файл."}, status=400)
    if not code or not title:
        return JsonResponse({"ok": False, "message": "Вкажіть назву і код сценарію."}, status=400)
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
        for chunk in upload.chunks():
            tmp.write(chunk)
        temp_path = Path(tmp.name)
    try:
        markers = sorted(set(scan_docx_markers(temp_path)))
    finally:
        temp_path.unlink(missing_ok=True)
    if not markers:
        return JsonResponse({"ok": False, "message": "DOCX не містить маркерів {{...}}."}, status=400)

    fields = [_marker_field(marker) for marker in markers]
    scalars, blocks = {}, []
    for marker, field in zip(markers, fields):
        source = (field.get("autofill") or [field["key"]])[0]
        if field["type"] == "textarea":
            blocks.append({"marker": "{{" + marker + "}}", "source": source, "transform": "lines"})
        else:
            scalars["{{" + marker + "}}"] = source

    definition = {
        "code": code,
        "schema": "1.0",
        "document": {
            "id": code, "title": title, "category": category,
            "description": "Створено через SLS AI-assisted Document Builder.",
            "version": "1.0", "template": f"{code}/template.docx",
            "output_title": title, "language": "uk", "jurisdiction": "UA",
            "status": "draft", "author": "Адвокатське бюро Юрія Станька", "tags": [],
        },
        "sources": {
            "allowed": ["case", "client", "contract", "service"],
            "required": False,
            "priority": ["case", "client", "contract", "service", "manual"],
            "allow_manual": True,
        },
        "groups": [{"key": "main", "title": "Дані документа", "description": "Автоматично створена Smart Form.", "fields": fields}],
        "render": {"computed": [], "scalars": scalars, "blocks": blocks, "conditionals": []},
        "validation": {"rules": []},
        "ui": {"menu_title": title, "submit_label": "Згенерувати DOCX", "show_source_summary": True},
        "output": {"formats": ["docx", "pdf"], "primary": "docx", "auto_pdf": True, "viewer": True, "print": True, "download_docx": True, "download_pdf": True, "open_after_generate": True},
        "storage": {"strategy": "source_generated_documents", "folder_name": "13_Згенеровані документи", "preview_subfolder": "_preview", "overwrite": False},
        "workflow": {"actions": ["preview", "save_docx"], "default_action": "save_docx", "require_validation": True},
        "permissions": {"roles": [], "actions": {}, "deny_by_default": False},
        "history": {"enabled": True, "save_versions": True, "audit": True, "retain": 0},
        "ai": {"enabled": True, "summary": False, "suggestions": True, "required_documents_check": False, "legal_review": False, "risk_check": False},
    }
    scenario_repository.save_uploaded_template(upload, code, "template.docx")
    path = scenario_repository.save(definition)
    return JsonResponse({"ok": True, "message": "Сценарій створено як чернетку і додано до бібліотеки.", "code": code, "path": str(path)}, json_dumps_params={"ensure_ascii": False})

_FIELD_TYPES = {
    "text", "textarea", "richtext", "date", "datetime", "number", "money",
    "email", "phone", "address", "boolean", "checkbox", "select",
    "multiselect", "person", "contract", "attachments",
}


def _sync_legacy_fields(definition: dict[str, Any]) -> None:
    """Keep root `fields` compatible with canonical grouped fields."""
    definition["fields"] = [
        dict(field, section=str(group.get("key") or "main"))
        for group in definition.get("groups", []) or []
        for field in group.get("fields", []) or []
    ]


@builder_required
@require_http_methods(["GET", "POST"])
def documents_fields_editor(request, scenario_code: str):
    try:
        definition = scenario_repository.load(scenario_code)
    except Exception:
        return redirect("sls_document_engine:documents_library")

    if request.method == "POST":
        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError):
            return JsonResponse({"ok": False, "message": "Некоректний JSON."}, status=400)

        incoming_groups = payload.get("groups") or []
        groups: list[dict[str, Any]] = []
        seen: set[str] = set()

        for group_index, raw_group in enumerate(incoming_groups):
            if not isinstance(raw_group, dict):
                continue
            group_key = str(raw_group.get("key") or f"group_{group_index + 1}").strip()
            group = {
                "key": group_key,
                "title": str(raw_group.get("title") or "Дані документа").strip(),
                "description": str(raw_group.get("description") or "").strip(),
                "fields": [],
            }
            for field_index, raw_field in enumerate(raw_group.get("fields") or []):
                if not isinstance(raw_field, dict):
                    continue
                key = str(raw_field.get("key") or "").strip()
                if not key or key in seen:
                    continue
                seen.add(key)
                field_type = str(raw_field.get("type") or "text").strip()
                if field_type not in _FIELD_TYPES:
                    field_type = "text"

                original = next(
                    (
                        field
                        for existing_group in definition.get("groups", []) or []
                        for field in existing_group.get("fields", []) or []
                        if str(field.get("key") or "") == key
                    ),
                    {},
                )
                field = dict(original)
                field.update({
                    "key": key,
                    "name": key,
                    "label": str(raw_field.get("label") or key).strip(),
                    "type": field_type,
                    "required": bool(raw_field.get("required")),
                    "editable": bool(raw_field.get("editable", True)),
                    "show_in_workspace": bool(raw_field.get("show_in_workspace", True)),
                    "rows": int(raw_field.get("rows") or original.get("rows") or 3),
                })
                if not field.get("marker") and raw_field.get("marker"):
                    field["marker"] = str(raw_field.get("marker")).strip()
                group["fields"].append(field)
            groups.append(group)

        definition["groups"] = groups
        _sync_legacy_fields(definition)
        try:
            scenario_repository.save(definition, old_code=scenario_code)
        except Exception as exc:
            return JsonResponse(
                {"ok": False, "message": f"Не вдалося зберегти поля: {exc}"},
                status=400,
                json_dumps_params={"ensure_ascii": False},
            )
        return JsonResponse(
            {"ok": True, "message": "Поля сценарію збережено."},
            json_dumps_params={"ensure_ascii": False},
        )

    marker_report = scenario_repository.marker_report(definition)
    docx_markers = set(marker_report.get("docx_markers") or marker_report.get("markers") or [])
    groups = []
    for group in definition.get("groups", []) or []:
        fields = []
        for field in group.get("fields", []) or []:
            marker = str(field.get("marker") or "").strip().strip("{} ")
            fields.append({
                "key": str(field.get("key") or ""),
                "label": str(field.get("label") or field.get("key") or ""),
                "type": str(field.get("type") or "text"),
                "required": bool(field.get("required")),
                "editable": bool(field.get("editable", True)),
                "show_in_workspace": field.get("show_in_workspace", field.get("ui_hidden") is not True) is not False,
                "rows": int(field.get("rows") or 3),
                "marker": str(field.get("marker") or ""),
                "used_in_docx": bool(marker and marker in docx_markers),
            })
        groups.append({
            "key": str(group.get("key") or ""),
            "title": str(group.get("title") or "Дані документа"),
            "description": str(group.get("description") or ""),
            "fields": fields,
        })

    return render(request, "sls_document_engine/documents_fields_editor.html", {
        "scenario_code": scenario_code,
        "scenario_title": str((definition.get("document") or {}).get("title") or scenario_code),
        "groups_json": json.dumps(groups, ensure_ascii=False),
        "field_types_json": json.dumps(sorted(_FIELD_TYPES), ensure_ascii=False),
    })

def _load_definition_or_404(code: str) -> dict[str, Any]:
    try:
        return scenario_repository.load(code)
    except Exception as exc:
        raise Http404("Сценарій документа не знайдено") from exc


def _marker_rows(definition: dict[str, Any]) -> list[dict[str, Any]]:
    report = scenario_repository.marker_report(definition)
    markers = report.get("docx_markers") or report.get("markers") or []
    plan = mapping_plan_json(markers, definition, include_suggestions=True)
    entries = {str(item.get("marker") or ""): item for item in plan.get("entries", [])}
    rows = []
    for marker in markers:
        entry = entries.get(str(marker), {})
        rows.append({
            "marker": str(marker),
            "status": str(entry.get("status") or "unmapped"),
            "source": str(entry.get("source") or ""),
            "field": str(entry.get("field") or ""),
            "transform": str(entry.get("transform") or ""),
            "required": bool(entry.get("required")),
        })
    return rows


@builder_required
@require_http_methods(["GET", "POST"])
def documents_scenario_editor(request, scenario_code: str):
    definition = _load_definition_or_404(scenario_code)

    if request.method == "POST":
        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError):
            return JsonResponse({"ok": False, "message": "Некоректний JSON."}, status=400)

        document = definition.setdefault("document", {})
        document["title"] = str(payload.get("title") or document.get("title") or scenario_code).strip()
        document["category"] = str(payload.get("category") or document.get("category") or "").strip()
        document["description"] = str(payload.get("description") or document.get("description") or "").strip()
        document["version"] = str(payload.get("version") or document.get("version") or "1.0").strip()
        document["status"] = str(payload.get("status") or document.get("status") or "draft").strip()

        sources = definition.setdefault("sources", {})
        allowed = payload.get("allowed_sources")
        if isinstance(allowed, list):
            sources["allowed"] = [
                str(value) for value in allowed
                if str(value) in {"case", "client", "contract", "service"}
            ]

        saved = scenario_repository.save_draft(definition, old_code=scenario_code)
        return JsonResponse({
            "ok": True,
            "message": "Налаштування сценарію збережено.",
            "path": str(saved),
        }, json_dumps_params={"ensure_ascii": False})

    document = definition.get("document") or {}
    report = scenario_repository.marker_report(definition)
    summary = report.get("summary") or {}
    marker_count = (
        summary.get("unique")
        or summary.get("unique_markers")
        or summary.get("total")
        or len(report.get("docx_markers") or report.get("markers") or [])
        or 0
    )
    return render(request, "sls_document_engine/documents_scenario_editor.html", {
        "definition": definition,
        "document": document,
        "scenario_code": scenario_code,
        "marker_rows": _marker_rows(definition),
        "marker_report": report,
        "marker_count": marker_count,
        "versions": scenario_repository.list_versions(scenario_code),
    })


@builder_required
@require_POST
def documents_replace_template(request, scenario_code: str):
    definition = _load_definition_or_404(scenario_code)
    upload = request.FILES.get("template")
    if not upload or not upload.name.lower().endswith(".docx"):
        return JsonResponse({"ok": False, "message": "Оберіть DOCX-шаблон."}, status=400)
    scenario_repository.save_uploaded_template(upload, scenario_code, "template.docx")
    report = scenario_repository.marker_report(definition)
    return JsonResponse({
        "ok": True,
        "message": "DOCX-шаблон замінено й повторно проскановано.",
        "marker_count": len(report.get("docx_markers") or report.get("markers") or []),
        "report": report,
    }, json_dumps_params={"ensure_ascii": False})


@builder_required
@require_GET
def documents_mapping_inspector(request, scenario_code: str):
    definition = _load_definition_or_404(scenario_code)
    report = scenario_repository.marker_report(definition)
    markers = report.get("docx_markers") or report.get("markers") or []
    plan = mapping_plan_json(markers, definition, include_suggestions=True)
    return JsonResponse({
        "ok": True,
        "scenario": scenario_code,
        "mapping_plan": plan,
        "marker_report": report,
    }, json_dumps_params={"ensure_ascii": False})


@builder_required
@require_POST
def documents_context_inspector(request, scenario_code: str):
    definition = _load_definition_or_404(scenario_code)
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = {}
    object_type = str(payload.get("object_type") or "").strip()
    object_id = payload.get("object_id")
    manual_data = payload.get("manual_data") or {}

    source_obj = get_source(object_type, object_id) if object_type and object_id else None
    if source_obj is None:
        return JsonResponse({"ok": False, "message": "Оберіть реальне джерело SLS."}, status=400)

    marker_report = scenario_repository.marker_report(definition)
    preview = build_preview_context(
        definition,
        marker_report,
        object_type=object_type,
        source_obj=source_obj,
        manual_data=manual_data,
    )
    return JsonResponse({
        "ok": True,
        "preview": preview,
    }, json_dumps_params={"ensure_ascii": False})


@builder_required
@require_POST
def documents_explain_field(request, scenario_code: str):
    _load_definition_or_404(scenario_code)
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = {}
    marker = str(payload.get("marker") or "").strip()
    status = str(payload.get("status") or "unresolved").strip()
    source = str(payload.get("source") or "unknown").strip()
    field = str(payload.get("field") or "").strip()
    reason = str(payload.get("reason") or "").strip()

    if status == "unmapped":
        explanation = "Маркер є у DOCX, але не має mapping. Відкрийте вкладку Mapping і призначте поле SLS або ручне поле."
    elif source == "unknown":
        explanation = "Mapping існує, але джерело не визначене. Перевірте field path або зробіть поле ручним."
    elif reason:
        explanation = reason
    elif field:
        explanation = f"Система читає «{field}» із джерела «{source}». Якщо значення порожнє, воно відсутнє у вибраному об’єкті SLS або має інший canonical path."
    else:
        explanation = "Поле не має прямого джерела. Для computed/block mapping перевірте умови, defaults і вхідні значення."

    return JsonResponse({
        "ok": True,
        "marker": marker,
        "explanation": explanation,
        "mode": "deterministic_explain",
    }, json_dumps_params={"ensure_ascii": False})


@builder_required
@require_POST
def documents_archive_scenario(request, scenario_code: str):
    definition = _load_definition_or_404(scenario_code)
    definition.setdefault("document", {})["status"] = "archived"
    scenario_repository.save_draft(definition, old_code=scenario_code)
    return JsonResponse({
        "ok": True,
        "message": "Сценарій архівовано. Файли й історію не видалено.",
    }, json_dumps_params={"ensure_ascii": False})


@builder_required
@require_POST
def documents_duplicate_scenario(request, scenario_code: str):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = {}
    new_code = str(payload.get("code") or "").strip()
    new_title = str(payload.get("title") or "").strip()
    if not new_code or not new_title:
        return JsonResponse({"ok": False, "message": "Вкажіть новий код і назву."}, status=400)
    path = scenario_repository.duplicate(scenario_code, new_code, new_title)
    return JsonResponse({
        "ok": True,
        "message": "Сценарій дубльовано.",
        "code": new_code,
        "path": str(path),
    }, json_dumps_params={"ensure_ascii": False})

