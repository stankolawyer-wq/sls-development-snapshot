from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponseRedirect, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.clickjacking import xframe_options_sameorigin

from .scenario_engine import get_scenario, get_scenarios, scenario_manifest
from .metadata_engine import user_can
from .viewer_service import (
    content_type,
    convert_to_pdf,
    download_url,
    file_preview,
    pdf_url,
    print_url,
    resolve_document_path,
)


def _safe_return_url(request) -> str:
    return request.GET.get("return_url") or request.GET.get("return") or ""


@login_required
def view_document(request):
    """Backward-compatible path viewer backed by the Universal File Platform."""
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("Файл не знайдено або доступ заборонено")

    title = request.GET.get("title") or path.stem
    source = request.GET.get("source") or ""
    return_url = _safe_return_url(request)

    # Register every viewed SLS file and capture an immutable first/current version.
    history_url = ""
    try:
        from sls_file_platform.services import ensure_asset_for_path, viewer_url as asset_viewer_url
        asset = ensure_asset_for_path(path, title=title, source_label=source, user=request.user)
        history_url = asset_viewer_url(asset, return_url=return_url)
    except Exception:
        asset = None

    preview = file_preview(path)
    pdf = preview.get("pdf_path") if preview.get("kind") == "pdf" else None

    return render(request, "sls_document_engine/viewer.html", {
        "title": title,
        "source": source,
        "document_path": str(path),
        "document_name": path.name,
        "preview": preview,
        "has_pdf": bool(pdf),
        "pdf_url": pdf_url(path) if pdf else "",
        "download_url": download_url(path),
        "print_url": print_url(path),
        "return_url": return_url,
        "history_url": history_url,
    })


@login_required
@xframe_options_sameorigin
def raw_document(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("Файл не знайдено")
    response = FileResponse(path.open("rb"), as_attachment=False, filename=path.name, content_type=content_type(path))
    response["Content-Disposition"] = f'inline; filename="{path.name}"'
    response["X-Frame-Options"] = "SAMEORIGIN"
    return response


@login_required
@xframe_options_sameorigin
def pdf_document(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
        pdf = convert_to_pdf(path)
    except Exception:
        raise Http404("PDF preview недоступний")
    if not pdf:
        raise Http404("PDF preview недоступний: формат не конвертується або LibreOffice не знайдено")
    response = FileResponse(pdf.open("rb"), as_attachment=False, filename=pdf.name, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{pdf.name}"'
    response["X-Frame-Options"] = "SAMEORIGIN"
    response["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response


@login_required
def download_document(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("Файл не знайдено")
    try:
        from sls_file_platform.services import ensure_asset_for_path, audit
        asset = ensure_asset_for_path(path, title=request.GET.get("title") or path.stem, user=request.user)
        audit(asset, "download", user=request.user, version=asset.current_version, request=request)
    except Exception:
        pass
    return FileResponse(path.open("rb"), as_attachment=True, filename=path.name, content_type=content_type(path))


@login_required
def print_document(request):
    raw_path = request.GET.get("path") or ""
    try:
        path = resolve_document_path(raw_path)
    except Exception:
        raise Http404("Файл не знайдено")
    preview = file_preview(path)
    if not preview.get("printable"):
        q = request.GET.urlencode()
        return HttpResponseRedirect(reverse("sls_document_viewer:view") + ("?" + q if q else ""))
    return render(request, "sls_document_engine/print.html", {
        "preview": preview,
        "pdf_url": pdf_url(path) if preview.get("kind") == "pdf" else "",
        "raw_url": reverse("sls_document_engine:raw") + "?" + request.GET.urlencode(),
        "document_path": str(path),
        "document_name": path.name,
    })


@login_required
def definitions_manifest(request):
    allowed_codes = {
        code for code, scenario in get_scenarios().items()
        if user_can(scenario.get("metadata", scenario), request.user, "generate")
    }
    items = [item for item in scenario_manifest() if item.get("code") in allowed_codes]
    return JsonResponse({"schema": "1.0", "count": len(items), "definitions": items}, json_dumps_params={"ensure_ascii": False})


@login_required
def definition_detail(request, scenario_code: str):
    try:
        scenario = get_scenario(scenario_code)
    except KeyError:
        raise Http404("Document definition not found")
    if not user_can(scenario.get("metadata", scenario), request.user, "generate"):
        raise Http404("Document definition not found")
    payload = {
        "code": scenario_code,
        "metadata": scenario.get("metadata", {}),
        "groups": scenario.get("groups", []),
        "render": scenario.get("render", {}),
        "validation": scenario.get("validation", {}),
    }
    return JsonResponse(payload, json_dumps_params={"ensure_ascii": False})
