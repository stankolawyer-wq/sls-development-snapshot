from __future__ import annotations

from pathlib import Path

from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponseBadRequest, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from sls_document_engine.viewer_service import (
    content_type,
    convert_to_pdf,
    file_preview,
    resolve_document_path,
)

from .models import FileAsset, FileVersion
from .services import audit, restore_version


def _version_for_request(asset, request):
    raw = request.GET.get("version")
    if raw:
        try:
            return asset.versions.get(version_number=int(raw))
        except (ValueError, FileVersion.DoesNotExist):
            raise Http404("Версію не знайдено")
    return asset.current_version


def _path_for(asset, version):
    raw = version.stored_path if version else asset.current_path
    try:
        return resolve_document_path(raw)
    except Exception:
        raise Http404("Файл не знайдено або доступ заборонено")


@login_required
def view_file(request, asset_id):
    asset = get_object_or_404(FileAsset, pk=asset_id, is_active=True)
    version = _version_for_request(asset, request)
    path = _path_for(asset, version)
    preview = file_preview(path)
    audit(asset, "view", user=request.user, version=version, request=request)
    return render(request, "sls_file_platform/viewer.html", {
        "asset": asset,
        "version": version,
        "versions": asset.versions.all(),
        "preview": preview,
        "return_url": request.GET.get("return_url", ""),
        "download_url": reverse("sls_file_platform:download", kwargs={"asset_id": asset.pk}) + (f"?version={version.version_number}" if version else ""),
        "print_url": reverse("sls_file_platform:print", kwargs={"asset_id": asset.pk}) + (f"?version={version.version_number}" if version else ""),
    })


def _range_response(request, path, mime):
    range_header = request.headers.get("Range", "").strip()
    file_size = path.stat().st_size
    if not range_header.startswith("bytes="):
        response = FileResponse(path.open("rb"), as_attachment=False, filename=path.name, content_type=mime)
        response["Accept-Ranges"] = "bytes"
        response["Content-Length"] = str(file_size)
        response["Content-Disposition"] = f'inline; filename="{path.name}"'
        return response
    try:
        value = range_header.split("=", 1)[1].split(",", 1)[0]
        start_text, end_text = value.split("-", 1)
        start = int(start_text) if start_text else 0
        end = int(end_text) if end_text else file_size - 1
        end = min(end, file_size - 1)
        if start < 0 or end < start or start >= file_size:
            raise ValueError
    except ValueError:
        response = StreamingHttpResponse(status=416)
        response["Content-Range"] = f"bytes */{file_size}"
        return response
    length = end - start + 1
    def iterator():
        with path.open("rb") as stream:
            stream.seek(start)
            remaining = length
            while remaining > 0:
                chunk = stream.read(min(1024 * 1024, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk
    response = StreamingHttpResponse(iterator(), status=206, content_type=mime)
    response["Content-Length"] = str(length)
    response["Content-Range"] = f"bytes {start}-{end}/{file_size}"
    response["Accept-Ranges"] = "bytes"
    response["Content-Disposition"] = f'inline; filename="{path.name}"'
    return response


@login_required
def raw_file(request, asset_id):
    asset = get_object_or_404(FileAsset, pk=asset_id, is_active=True)
    version = _version_for_request(asset, request)
    path = _path_for(asset, version)
    response = _range_response(request, path, content_type(path))
    response["X-Frame-Options"] = "SAMEORIGIN"
    return response


@login_required
def pdf_file(request, asset_id):
    asset = get_object_or_404(FileAsset, pk=asset_id, is_active=True)
    version = _version_for_request(asset, request)
    path = _path_for(asset, version)
    pdf = convert_to_pdf(path)
    if not pdf:
        raise Http404("PDF preview недоступний")
    response = FileResponse(pdf.open("rb"), as_attachment=False, filename=pdf.name, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{pdf.name}"'
    response["X-Frame-Options"] = "SAMEORIGIN"
    return response


@login_required
def download_file(request, asset_id):
    asset = get_object_or_404(FileAsset, pk=asset_id, is_active=True)
    version = _version_for_request(asset, request)
    path = _path_for(asset, version)
    audit(asset, "download", user=request.user, version=version, request=request)
    return FileResponse(path.open("rb"), as_attachment=True, filename=path.name, content_type=content_type(path))


@login_required
def print_file(request, asset_id):
    asset = get_object_or_404(FileAsset, pk=asset_id, is_active=True)
    version = _version_for_request(asset, request)
    path = _path_for(asset, version)
    preview = file_preview(path)
    audit(asset, "print", user=request.user, version=version, request=request)
    return render(request, "sls_file_platform/print.html", {
        "asset": asset,
        "version": version,
        "preview": preview,
    })


@login_required
@require_POST
def restore_file_version(request, asset_id, version_number):
    asset = get_object_or_404(FileAsset, pk=asset_id, is_active=True)
    version = get_object_or_404(FileVersion, asset=asset, version_number=version_number)
    if not request.user.is_staff:
        return HttpResponseBadRequest("Відновлення версій доступне лише працівникам SLS")
    restore_version(version, user=request.user)
    return redirect("sls_file_platform:view", asset_id=asset.pk)
