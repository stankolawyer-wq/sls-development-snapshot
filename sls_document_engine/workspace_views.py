"""Unified end-user workspace for SLS document generation.

This is the daily-use UI. Scenario Designer remains an administrative tool.
"""
from __future__ import annotations

import json
from typing import Any, Mapping

from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from .context_provider import (
    SOURCE_TYPE_CHOICES,
    apply_scenario_autofill,
    get_source,
    render_docx,
    search_sources,
    source_label,
)
from .scenario_engine import get_scenario, get_scenarios, iter_fields
from .services import document_viewer_urls


def _json(request) -> dict[str, Any]:
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}


def _scenario_for_user(code: str, user) -> dict[str, Any]:
    try:
        scenario = get_scenario(code)
    except KeyError as exc:
        raise Http404("Сценарій документа не знайдено") from exc
    status = str((scenario.get("document") or {}).get("status") or "active")
    if status == "archived":
        raise Http404("Сценарій документа неактивний")
    return scenario


def _serialize_field(field: Mapping[str, Any], initial: Mapping[str, Any]) -> dict[str, Any]:
    key = str(field.get("key") or field.get("name") or "")
    choices = field.get("choices") or []
    normalized_choices = []
    for choice in choices:
        if isinstance(choice, Mapping):
            normalized_choices.append({
                "value": str(choice.get("value") or choice.get("key") or ""),
                "label": str(choice.get("label") or choice.get("title") or choice.get("value") or ""),
            })
        elif isinstance(choice, (list, tuple)) and len(choice) >= 2:
            normalized_choices.append({"value": str(choice[0]), "label": str(choice[1])})
        else:
            normalized_choices.append({"value": str(choice), "label": str(choice)})
    return {
        "key": key,
        "label": str(field.get("label") or key),
        "type": str(field.get("type") or "text"),
        "required": bool(field.get("required")),
        "editable": bool(field.get("editable", True)),
        "rows": int(field.get("rows") or 3),
        "help_text": str(field.get("help_text") or field.get("description") or ""),
        "choices": normalized_choices,
        "value": initial.get(key, field.get("initial", "")),
    }


def _workspace_scenario_payload(scenario: Mapping[str, Any], initial: Mapping[str, Any] | None = None) -> dict[str, Any]:
    initial = dict(initial or {})
    document = scenario.get("document") or {}
    groups = []
    for group in scenario.get("groups") or []:
        fields = [
            _serialize_field(field, initial)
            for field in group.get("fields") or []
            if str(field.get("type") or "") not in {"hidden", "static_block"}
            and field.get("show_in_workspace", field.get("ui_hidden") is not True) is not False
        ]
        if fields:
            groups.append({
                "key": str(group.get("key") or ""),
                "title": str(group.get("title") or "Дані документа"),
                "description": str(group.get("description") or ""),
                "fields": fields,
            })
    return {
        "code": str(scenario.get("code") or ""),
        "title": str(document.get("title") or scenario.get("title") or ""),
        "description": str(document.get("description") or ""),
        "category": str(document.get("category") or ""),
        "template": str(document.get("template") or ""),
        "allowed_sources": list((scenario.get("sources") or {}).get("allowed") or []),
        "groups": groups,
    }


def _merge_values(scenario: Mapping[str, Any], initial: Mapping[str, Any], supplied: Mapping[str, Any]) -> dict[str, Any]:
    result = dict(initial)
    for field in iter_fields(scenario):
        key = str(field.get("key") or "")
        field_type = str(field.get("type") or "text")
        if not key:
            continue
        if field_type in {"boolean", "checkbox"}:
            result[key] = bool(supplied.get(key, False))
        elif key in supplied:
            submitted = supplied.get(key)
            # Browser forms submit empty strings for fields the user did not
            # touch. Preserve a non-empty SLS/autofill/default value instead
            # of silently replacing it with an empty string.
            if submitted not in (None, "") or result.get(key) in (None, ""):
                result[key] = submitted
    # Preserve any explicit renderer values sent by future workspace versions.
    for key, value in supplied.items():
        if key not in result and not str(key).startswith("_"):
            result[str(key)] = value
    return result


def _project_form_values_to_render_paths(
    scenario: Mapping[str, Any],
    data: dict[str, Any],
) -> dict[str, Any]:
    """Make explicit Smart Form values authoritative for rendering.

    Historical scenarios can expose a form key such as ``court.address`` while
    their render mapping still points to ``case.court.address``.  The form key
    is the value the user edited, so copy it to every render source attached to
    the same DOCX marker.  This is generic and applies to all scenarios.
    """
    result = dict(data)
    marker_to_form_key: dict[str, str] = {}
    for field in iter_fields(scenario):
        key = str(field.get("key") or "").strip()
        marker = str(field.get("marker") or ("{{" + key + "}}" if key else "")).strip()
        if key and marker:
            marker_to_form_key[marker] = key

    render = scenario.get("render", {}) or {}
    scalars = render.get("scalars", {}) or {}
    if isinstance(scalars, Mapping):
        for marker, mapping in scalars.items():
            form_key = marker_to_form_key.get(str(marker).strip())
            if not form_key or form_key not in result:
                continue
            form_value = result.get(form_key)
            if form_value in (None, ""):
                continue
            if isinstance(mapping, Mapping):
                render_path = str(
                    mapping.get("field")
                    or mapping.get("path")
                    or mapping.get("source_field")
                    or ""
                ).strip()
            else:
                render_path = str(mapping or "").strip()
            if render_path:
                result[render_path] = form_value

    for item in render.get("blocks", []) or []:
        if not isinstance(item, Mapping):
            continue
        marker = str(item.get("marker") or "").strip()
        form_key = marker_to_form_key.get(marker)
        if not form_key or form_key not in result:
            continue
        form_value = result.get(form_key)
        if form_value in (None, ""):
            continue
        render_path = str(
            item.get("field")
            or item.get("path")
            or item.get("source_field")
            or item.get("source")
            or ""
        ).strip()
        if render_path:
            result[render_path] = form_value

    return result


def _field_visible_in_workspace(field: Mapping[str, Any]) -> bool:
    """Return whether the field is an editable part of the daily Workspace."""
    field_type = str(field.get("type") or "")
    if field_type in {"hidden", "static_block"}:
        return False
    if field.get("show_in_workspace") is False:
        return False
    if field.get("ui_hidden") is True:
        return False
    return True


def _validate_required(scenario: Mapping[str, Any], data: Mapping[str, Any]) -> list[dict[str, str]]:
    """Validate only user-facing required fields.

    Hidden/service fields are configuration values, not fields the user can
    fill in Workspace. Their readiness belongs to scenario validation and the
    render guard, not to the daily form validation.
    """
    errors = []
    for field in iter_fields(scenario):
        if not field.get("required") or not _field_visible_in_workspace(field):
            continue
        key = str(field.get("key") or "")
        value = data.get(key)
        if value in (None, "", [], {}):
            errors.append({
                "key": key,
                "message": f"Заповніть поле «{field.get('label') or key}».",
            })
    return errors


@login_required
def document_workspace(request):
    scenarios = []
    for code, scenario in sorted(
        get_scenarios().items(),
        key=lambda item: str((item[1].get("document") or {}).get("title") or item[0]).lower(),
    ):
        document = scenario.get("document") or {}
        if str(document.get("status") or "active") == "archived":
            continue
        scenarios.append({
            "code": code,
            "title": str(document.get("title") or code),
            "category": str(document.get("category") or ""),
            "description": str(document.get("description") or ""),
        })
    return render(request, "sls_document_engine/document_workspace.html", {
        "scenarios": scenarios,
        "source_choices": SOURCE_TYPE_CHOICES,
        "initial_scenario": request.GET.get("scenario", ""),
        "initial_object_type": request.GET.get("object_type", ""),
        "initial_object_id": request.GET.get("object_id", ""),
        "is_designer": bool(request.user.is_staff or request.user.is_superuser),
    })


@login_required
@require_GET
def workspace_scenario(request, scenario_code: str):
    scenario = _scenario_for_user(scenario_code, request.user)
    return JsonResponse(
        {"ok": True, "scenario": _workspace_scenario_payload(scenario)},
        json_dumps_params={"ensure_ascii": False},
    )


@login_required
@require_GET
def workspace_source_search(request):
    object_type = str(request.GET.get("object_type") or "")
    query = str(request.GET.get("q") or "")
    try:
        limit = min(max(int(request.GET.get("limit") or 30), 1), 100)
    except ValueError:
        limit = 30
    allowed = {value for value, _label in SOURCE_TYPE_CHOICES}
    if object_type not in allowed:
        return JsonResponse({"ok": False, "message": "Некоректний тип джерела."}, status=400)
    results = search_sources(object_type, query, limit=limit)
    return JsonResponse({
        "ok": True,
        "results": [
            {"id": str(item["object_id"]), "label": str(item["label"])}
            for item in results
        ],
    }, json_dumps_params={"ensure_ascii": False})


@login_required
@require_POST
def workspace_autofill(request):
    payload = _json(request)
    code = str(payload.get("scenario") or "")
    object_type = str(payload.get("object_type") or "")
    object_id = payload.get("object_id")
    scenario = _scenario_for_user(code, request.user)
    if object_type not in set((scenario.get("sources") or {}).get("allowed") or []):
        return JsonResponse({"ok": False, "message": "Це джерело не дозволене сценарієм."}, status=400)
    source_obj = get_source(object_type, object_id)
    if source_obj is None:
        return JsonResponse({"ok": False, "message": "Джерело SLS не знайдено."}, status=404)
    initial = apply_scenario_autofill(code, object_type, source_obj)
    return JsonResponse({
        "ok": True,
        "source_label": source_label(object_type, source_obj),
        "scenario": _workspace_scenario_payload(scenario, initial),
    }, json_dumps_params={"ensure_ascii": False})


def _generate(request, *, preview: bool):
    payload = _json(request)
    code = str(payload.get("scenario") or "")
    object_type = str(payload.get("object_type") or "")
    object_id = payload.get("object_id")
    supplied = payload.get("values") or {}
    scenario = _scenario_for_user(code, request.user)
    source_obj = get_source(object_type, object_id)
    if source_obj is None:
        return JsonResponse({"ok": False, "message": "Оберіть джерело SLS."}, status=400)
    initial = apply_scenario_autofill(code, object_type, source_obj)
    data = _merge_values(scenario, initial, supplied)
    data = _project_form_values_to_render_paths(scenario, data)
    errors = _validate_required(scenario, data)
    if errors:
        return JsonResponse({
            "ok": False,
            "message": "Заповніть обов’язкові поля.",
            "field_errors": errors,
        }, status=400, json_dumps_params={"ensure_ascii": False})
    try:
        path = render_docx(code, data, object_type, source_obj, preview=preview)
        urls = document_viewer_urls(
            path,
            title=str((scenario.get("document") or {}).get("title") or code),
            return_url=request.build_absolute_uri("/document-engine/workspace/"),
            source="SLS Document Workspace",
        )
    except Exception as exc:
        return JsonResponse({
            "ok": False,
            "message": f"Не вдалося сформувати документ: {exc}",
        }, status=500, json_dumps_params={"ensure_ascii": False})
    return JsonResponse({
        "ok": True,
        "message": "Preview створено." if preview else "Документ успішно збережено.",
        "document": {
            "filename": path.name,
            "path": str(path),
            **urls,
        },
    }, json_dumps_params={"ensure_ascii": False})


@login_required
@require_POST
def workspace_preview(request):
    return _generate(request, preview=True)


@login_required
@require_POST
def workspace_generate(request):
    return _generate(request, preview=False)
