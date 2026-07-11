from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponseRedirect
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.urls import reverse

from sls_document_engine.forms import DynamicStudioForm, StudioSearchForm
from sls_document_engine.scenario_engine import get_scenario, get_scenarios
from sls_document_engine.services import (
    action_enabled,
    document_viewer_urls,
    ensure_pdf,
    output_enabled,
    user_can,
)
from sls_document_engine.context_provider import (
    apply_scenario_autofill,
    get_source,
    merge_scenario_data,
    render_docx,
    search_sources,
    source_label,
)
from sls_document_engine.viewer_service import resolve_document_path


def _query(**kwargs) -> str:
    cleaned = {k: v for k, v in kwargs.items() if v not in (None, "")}
    return urlencode(cleaned)


def _source_back_url(scenario_code: str, object_type: str, object_id: str) -> str:
    if scenario_code:
        return reverse("sls_document_studio_start", args=[scenario_code]) + "?" + _query(object_type=object_type, object_id=object_id)
    return reverse("sls_document_studio_home")


def _viewer_urls(request, path: Path, scenario_code: str = "", object_type: str = "", object_id: str = "") -> dict:
    """Use one canonical SLS Document Engine viewer for all generated files."""
    title = "Адвокатський запит" if scenario_code == "advocate_request" else path.stem
    return_url = _source_back_url(scenario_code, object_type, object_id) if (scenario_code or object_type or object_id) else reverse("sls_document_studio_home")
    return document_viewer_urls(path, title=title, return_url=return_url, source=object_type or "SLS Document Platform")


@login_required
def home(request):
    object_type = request.GET.get("object_type") or "case"
    q = request.GET.get("q") or ""
    object_id = request.GET.get("object_id") or ""
    selected = get_source(object_type, object_id)
    results = search_sources(object_type, q, limit=40) if (q or request.GET) else search_sources(object_type, "", limit=12)
    form = StudioSearchForm(initial={"object_type": object_type, "q": q})
    scenarios = {code: sc for code, sc in get_scenarios().items() if user_can(sc.get("metadata", sc), request.user, "generate")}
    return render(request, "sls_document_studio/home.html", {
        "form": form,
        "results": results,
        "selected": selected,
        "selected_label": source_label(object_type, selected) if selected else "",
        "object_type": object_type,
        "object_id": object_id,
        "scenarios": scenarios,
    })


@login_required
def start(request, scenario_code):
    try:
        scenario = get_scenario(scenario_code)
    except KeyError:
        raise Http404("Scenario not found")
    metadata = scenario.get("metadata", scenario)
    if not user_can(metadata, request.user, "generate"):
        raise PermissionDenied("У вас немає права генерувати цей документ.")
    source_priority = metadata.get("sources", {}).get("priority") or scenario.get("source_types") or ["case"]
    object_type = request.GET.get("object_type") or request.POST.get("object_type") or source_priority[0]
    if object_type not in scenario.get("source_types", []):
        object_type = scenario.get("source_types", ["case"])[0]
    object_id = request.GET.get("object_id") or request.POST.get("object_id") or ""
    q = request.GET.get("q") or ""
    source_obj = get_source(object_type, object_id)
    initial = apply_scenario_autofill(scenario_code, object_type, source_obj) if source_obj else apply_scenario_autofill(scenario_code, "client", None)
    results = search_sources(object_type, q, limit=20) if q else []

    if request.method == "POST":
        form = DynamicStudioForm(request.POST, request.FILES, scenario_code=scenario_code, initial_data=initial)
        action = request.POST.get("action") or metadata.get("workflow", {}).get("default_action", "save_docx")
        if action and not action_enabled(metadata, action):
            messages.error(request, "Ця дія вимкнена metadata сценарію.")
        elif form.is_valid():
            data = merge_scenario_data(scenario_code, initial, request.POST)
            data.update(form.cleaned_data)
            if action == "preview":
                path = render_docx(scenario_code, data, object_type, source_obj, preview=True)
                messages.success(request, "Preview DOCX створено з еталонного шаблону. Для друку SLS використовує цей самий файл.")
                urls = _viewer_urls(request, path, scenario_code, object_type, object_id)
                pdf_path = ensure_pdf(path) if output_enabled(metadata, "auto_pdf", True) and "pdf" in metadata.get("output", {}).get("formats", []) else None
                return render(request, "sls_document_studio/preview.html", {
                    "scenario": scenario,
                    "scenario_code": scenario_code,
                    "data": data,
                    "output_path": str(path),
                    "download_path": str(path),
                    "is_preview": True,
                    "source_label": source_label(object_type, source_obj) if source_obj else "",
                    "back_url": _source_back_url(scenario_code, object_type, object_id),
                    "has_pdf": bool(pdf_path),
                    "metadata": metadata,
                    "can_print": output_enabled(metadata, "print", True),
                    "can_view": output_enabled(metadata, "viewer", True),
                    "can_download_docx": output_enabled(metadata, "download_docx", True),
                    "can_download_pdf": output_enabled(metadata, "download_pdf", True),
                    **urls,
                })
            if action == "save_docx":
                path = render_docx(scenario_code, data, object_type, source_obj, preview=False)
                messages.success(request, f"Документ збережено: {path}")
                urls = _viewer_urls(request, path, scenario_code, object_type, object_id)
                pdf_path = ensure_pdf(path) if output_enabled(metadata, "auto_pdf", True) and "pdf" in metadata.get("output", {}).get("formats", []) else None
                return render(request, "sls_document_studio/preview.html", {
                    "scenario": scenario,
                    "scenario_code": scenario_code,
                    "data": data,
                    "output_path": str(path),
                    "download_path": str(path),
                    "is_preview": False,
                    "source_label": source_label(object_type, source_obj) if source_obj else "",
                    "back_url": _source_back_url(scenario_code, object_type, object_id),
                    "has_pdf": bool(pdf_path),
                    "metadata": metadata,
                    "can_print": output_enabled(metadata, "print", True),
                    "can_view": output_enabled(metadata, "viewer", True),
                    "can_download_docx": output_enabled(metadata, "download_docx", True),
                    "can_download_pdf": output_enabled(metadata, "download_pdf", True),
                    **urls,
                })
        messages.error(request, "Перевірте обов'язкові поля документа.")
    else:
        form = DynamicStudioForm(scenario_code=scenario_code, initial_data=initial)

    search_form = StudioSearchForm(initial={"object_type": object_type, "q": q})
    return render(request, "sls_document_studio/form.html", {
        "scenario": scenario,
        "scenario_code": scenario_code,
        "form": form,
        "search_form": search_form,
        "object_type": object_type,
        "object_id": object_id,
        "q": q,
        "source_obj": source_obj,
        "source_label": source_label(object_type, source_obj) if source_obj else "",
        "results": results,
        "scenarios": get_scenarios(),
        "metadata": metadata,
        "can_preview": action_enabled(metadata, "preview"),
        "can_save_docx": action_enabled(metadata, "save_docx"),
        "can_print": output_enabled(metadata, "print", True),
        "can_view": output_enabled(metadata, "viewer", True),
        "can_download_docx": output_enabled(metadata, "download_docx", True),
        "can_download_pdf": output_enabled(metadata, "download_pdf", True),
    })


@login_required
def viewer(request):
    raw_path = request.GET.get("path") or ""
    try:
        resolve_document_path(raw_path)
    except Exception:
        raise Http404("File not found")
    q = request.GET.urlencode()
    return HttpResponseRedirect(reverse("sls_document_viewer:view") + ("?" + q if q else ""))


@login_required
def pdf_preview(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("File not found")
    return HttpResponseRedirect(document_viewer_urls(path)["pdf_url"])


@login_required
def print_document(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("File not found")
    return HttpResponseRedirect(document_viewer_urls(path)["print_url"])


@login_required
def download_generated(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("File not found")
    return HttpResponseRedirect(document_viewer_urls(path)["download_url"])
