from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from sls_document_viewer.engine import (
    convert_to_pdf,
    docx_basic_html,
    resolve_document_path,
)
from .forms import DynamicStudioForm, StudioSearchForm
from .scenarios import SCENARIOS
from .studio_engine import (
    build_context,
    get_source,
    merge_data,
    render_docx,
    search_sources,
    source_label,
)


def _query(**kwargs) -> str:
    cleaned = {k: v for k, v in kwargs.items() if v not in (None, "")}
    return urlencode(cleaned)


def _viewer_urls(request, path: Path, scenario_code: str = "", object_type: str = "", object_id: str = "") -> dict:
    q = _query(path=str(path), scenario_code=scenario_code, object_type=object_type, object_id=object_id)
    return {
        "viewer_url": reverse("sls_document_viewer:view") + "?" + q,
        "download_url": reverse("sls_document_viewer:download") + "?" + _query(path=str(path)),
        "print_url": reverse("sls_document_viewer:print") + "?" + q,
        "pdf_url": reverse("sls_document_viewer:pdf") + "?" + _query(path=str(path)),
    }


def _source_back_url(scenario_code: str, object_type: str, object_id: str) -> str:
    if scenario_code:
        return reverse("sls_document_studio_start", args=[scenario_code]) + "?" + _query(object_type=object_type, object_id=object_id)
    return reverse("sls_document_studio_home")


@login_required
def home(request):
    object_type = request.GET.get("object_type") or "case"
    q = request.GET.get("q") or ""
    object_id = request.GET.get("object_id") or ""
    selected = get_source(object_type, object_id)
    results = search_sources(object_type, q, limit=40) if (q or request.GET) else search_sources(object_type, "", limit=12)
    form = StudioSearchForm(initial={"object_type": object_type, "q": q})
    return render(request, "sls_document_studio/home.html", {
        "form": form,
        "results": results,
        "selected": selected,
        "selected_label": source_label(object_type, selected) if selected else "",
        "object_type": object_type,
        "object_id": object_id,
        "scenarios": SCENARIOS,
    })


@login_required
def start(request, scenario_code):
    if scenario_code not in SCENARIOS:
        raise Http404("Scenario not found")
    scenario = SCENARIOS[scenario_code]
    object_type = request.GET.get("object_type") or request.POST.get("object_type") or scenario["source_types"][0]
    object_id = request.GET.get("object_id") or request.POST.get("object_id") or ""
    q = request.GET.get("q") or ""
    source_obj = get_source(object_type, object_id)
    initial = build_context(object_type, source_obj) if source_obj else build_context("client", None)
    results = search_sources(object_type, q, limit=20) if q else []

    if request.method == "POST":
        form = DynamicStudioForm(request.POST, scenario_code=scenario_code, initial_data=initial)
        data = merge_data(initial, request.POST)
        action = request.POST.get("action")
        if form.is_valid() or action in {"preview", "save_docx"}:
            if action == "preview":
                path = render_docx(scenario_code, data, object_type, source_obj, preview=True)
                messages.success(request, "Preview DOCX створено з еталонного шаблону. Для друку SLS використовує цей самий файл.")
                urls = _viewer_urls(request, path, scenario_code, object_type, object_id)
                pdf_path = convert_to_pdf(path)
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
                    **urls,
                })
            if action == "save_docx":
                path = render_docx(scenario_code, data, object_type, source_obj, preview=False)
                messages.success(request, f"Документ збережено: {path}")
                urls = _viewer_urls(request, path, scenario_code, object_type, object_id)
                pdf_path = convert_to_pdf(path)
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
        "scenarios": SCENARIOS,
    })


@login_required
def viewer(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except PermissionError:
        raise
    except Exception:
        raise Http404("File not found")

    pdf = convert_to_pdf(path)
    fallback_html = ""
    if not pdf and path.suffix.lower() == ".docx":
        fallback_html = docx_basic_html(path)

    scenario_code = request.GET.get("scenario_code") or ""
    object_type = request.GET.get("object_type") or ""
    object_id = request.GET.get("object_id") or ""
    urls = _viewer_urls(request, path, scenario_code, object_type, object_id)
    return render(request, "sls_document_studio/viewer.html", {
        "document_path": str(path),
        "has_pdf": bool(pdf),
        "pdf_path": str(pdf) if pdf else "",
        "pdf_url": urls["pdf_url"] if pdf else "",
        "download_url": urls["download_url"],
        "print_url": urls["print_url"],
        "fallback_html": fallback_html,
        "back_url": _source_back_url(scenario_code, object_type, object_id) if (scenario_code or object_type or object_id) else reverse("sls_document_studio_home"),
    })


@login_required
def pdf_preview(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("File not found")
    pdf = convert_to_pdf(path)
    if not pdf:
        raise Http404("PDF preview is not available")
    return FileResponse(open(pdf, "rb"), as_attachment=False, filename=pdf.name, content_type="application/pdf")


@login_required
def print_document(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("File not found")
    pdf = convert_to_pdf(path)
    if not pdf:
        # Fallback: print the viewer's basic HTML preview.
        q = request.GET.urlencode()
        return HttpResponseRedirect(reverse("sls_document_viewer:view") + ("?" + q if q else ""))
    pdf_url = reverse("sls_document_viewer:pdf") + "?" + _query(path=str(path))
    return render(request, "sls_document_studio/print.html", {"pdf_url": pdf_url, "document_path": str(path)})


@login_required
def download_generated(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("File not found")
    try:
        return FileResponse(open(path, "rb"), as_attachment=True, filename=path.name)
    except Exception:
        raise Http404("File not found")
