from __future__ import annotations

import hashlib
import html
import mimetypes
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.urls import reverse

# Universal format groups. Unknown formats remain downloadable.
PDF_EXTENSIONS = {".pdf"}
OFFICE_EXTENSIONS = {
    ".doc", ".docx", ".odt", ".rtf",
    ".xls", ".xlsx", ".ods", ".csv",
    ".ppt", ".pptx", ".odp",
}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".svg"}
VIDEO_EXTENSIONS = {".mp4", ".webm", ".ogg", ".mov", ".m4v", ".avi", ".mkv"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".oga", ".m4a", ".aac", ".flac"}
TEXT_EXTENSIONS = {".txt", ".log", ".md", ".json", ".xml", ".yaml", ".yml", ".ini", ".cfg", ".csv"}
# Security is root-based, not extension-based. This list is only used for rendering decisions.
SUPPORTED_EXTENSIONS = PDF_EXTENSIONS | OFFICE_EXTENSIONS | IMAGE_EXTENSIONS | VIDEO_EXTENSIONS | AUDIO_EXTENSIONS | TEXT_EXTENSIONS


def _path_setting(name: str):
    value = getattr(settings, name, None)
    return value if value else None


def candidate_roots() -> list[Path]:
    raw_roots = [
        _path_setting("BASE_DIR"),
        _path_setting("SLS_ROOT"),
        _path_setting("SLS_CLIENTS_ROOT"),
        _path_setting("SLS_CONSULTATIONS_ROOT"),
        _path_setting("SLS_SERVICES_ROOT"),
        _path_setting("CRM_CASES_ROOT"),
        _path_setting("DOCUMENT_TEMPLATES_ROOT"),
        _path_setting("MEDIA_ROOT"),
    ]
    roots: list[Path] = []
    for raw in raw_roots:
        if not raw:
            continue
        try:
            root = Path(raw).resolve()
            if root not in roots:
                roots.append(root)
        except Exception:
            continue
    return roots


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except Exception:
        return False


def resolve_document_path(raw_path: str) -> Path:
    """Resolve a file path inside approved SLS roots.

    Kept under the historical function name for backwards compatibility. The
    resolver now accepts any file extension; rendering support is decided later.
    """
    if not raw_path:
        raise FileNotFoundError("File path is empty")
    raw_path = str(raw_path).replace("\x00", "").strip().strip('"')
    path = Path(raw_path)
    if not path.is_absolute():
        path = Path(settings.BASE_DIR) / path
    path = path.resolve()
    roots = candidate_roots()
    if roots and not any(_is_relative_to(path, root) for root in roots):
        raise PermissionDenied("File path is outside SLS roots")
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(str(path))
    return path


def preview_cache_dir() -> Path:
    base = Path(getattr(settings, "MEDIA_ROOT", Path(settings.BASE_DIR) / "media"))
    cache = base / "sls_document_viewer_cache"
    cache.mkdir(parents=True, exist_ok=True)
    return cache


def _safe_short_stem(path: Path, max_len: int = 48) -> str:
    stem = path.stem or "file"
    cleaned = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in stem)
    cleaned = cleaned.strip("_") or "file"
    return cleaned[:max_len]


def cached_pdf_path(doc_path: Path) -> Path:
    key = f"{doc_path.resolve()}|{doc_path.stat().st_mtime_ns}".encode("utf-8", "ignore")
    digest = hashlib.sha256(key).hexdigest()[:24]
    return preview_cache_dir() / f"{_safe_short_stem(doc_path)}_{digest}.pdf"


def _word_com_convert(doc_path: Path, target: Path) -> bool:
    if os.name != "nt" or doc_path.suffix.lower() not in {".doc", ".docx", ".rtf"}:
        return False
    try:
        import pythoncom  # type: ignore
        import win32com.client  # type: ignore
    except Exception:
        return False
    word = doc = None
    try:
        pythoncom.CoInitialize()
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(doc_path), ReadOnly=True)
        doc.SaveAs(str(target), FileFormat=17)
        return target.exists()
    except Exception:
        return False
    finally:
        try:
            if doc is not None:
                doc.Close(False)
        except Exception:
            pass
        try:
            if word is not None:
                word.Quit()
        except Exception:
            pass
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass


def _libreoffice_binary() -> Optional[str]:
    configured = getattr(settings, "SLS_LIBREOFFICE_PATH", "") or os.environ.get("SLS_LIBREOFFICE_PATH", "")
    candidates = [
        configured,
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(candidate)
    return None


def _libreoffice_convert(doc_path: Path, target: Path) -> bool:
    soffice = _libreoffice_binary()
    if not soffice:
        return False
    with tempfile.TemporaryDirectory(prefix="sls_file_preview_") as tmp:
        tmp_dir = Path(tmp)
        try:
            subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(tmp_dir), str(doc_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=180,
            )
            # LibreOffice normally preserves the stem, but search as fallback.
            produced = tmp_dir / f"{doc_path.stem}.pdf"
            if not produced.exists():
                candidates = list(tmp_dir.glob("*.pdf"))
                produced = candidates[0] if candidates else produced
            if produced.exists():
                shutil.copyfile(produced, target)
                return True
        except Exception:
            return False
    return False


def convert_to_pdf(path: Path, force: bool = False) -> Optional[Path]:
    if path.suffix.lower() == ".pdf":
        return path
    if path.suffix.lower() not in OFFICE_EXTENSIONS:
        return None
    target = cached_pdf_path(path)
    if not force and target.exists() and target.stat().st_mtime_ns >= path.stat().st_mtime_ns:
        return target
    if _word_com_convert(path, target):
        return target
    if _libreoffice_convert(path, target):
        return target
    return None


def docx_basic_html(path: Path) -> str:
    try:
        from docx import Document
        doc = Document(path)
    except Exception:
        return "<p>Не вдалося прочитати DOCX для базового перегляду.</p>"
    parts: list[str] = []
    for p in doc.paragraphs:
        text = html.escape(p.text or "")
        parts.append(f"<p>{text if text.strip() else '&nbsp;'}</p>")
    for table in doc.tables:
        parts.append("<table>")
        for row in table.rows:
            parts.append("<tr>")
            for cell in row.cells:
                parts.append(f"<td>{html.escape(cell.text or '')}</td>")
            parts.append("</tr>")
        parts.append("</table>")
    return "\n".join(parts)


def read_text_preview(path: Path, max_bytes: int = 2 * 1024 * 1024) -> str:
    raw = path.read_bytes()[:max_bytes]
    for encoding in ("utf-8-sig", "utf-8", "cp1251", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="replace")
    if path.stat().st_size > max_bytes:
        text += "\n\n[Попередній перегляд обмежено першими 2 МБ файла]"
    return text


def content_type(path: Path) -> str:
    return mimetypes.guess_type(path.name)[0] or "application/octet-stream"


def file_preview(path: Path) -> dict:
    ext = path.suffix.lower()
    mime = content_type(path)
    if ext in PDF_EXTENSIONS:
        return {"kind": "pdf", "mime": mime, "pdf_path": path, "printable": True}
    if ext in OFFICE_EXTENSIONS:
        pdf = convert_to_pdf(path)
        if pdf:
            return {"kind": "pdf", "mime": "application/pdf", "pdf_path": pdf, "printable": True}
        if ext == ".docx":
            return {"kind": "html", "mime": mime, "html": docx_basic_html(path), "printable": True}
        return {"kind": "unknown", "mime": mime, "printable": False}
    if ext in IMAGE_EXTENSIONS:
        return {"kind": "image", "mime": mime, "printable": True}
    if ext in VIDEO_EXTENSIONS:
        return {"kind": "video", "mime": mime, "printable": False}
    if ext in AUDIO_EXTENSIONS:
        return {"kind": "audio", "mime": mime, "printable": False}
    if ext in TEXT_EXTENSIONS or mime.startswith("text/"):
        return {"kind": "text", "mime": mime, "text": read_text_preview(path), "printable": True}
    return {"kind": "unknown", "mime": mime, "printable": False}


def _query(path: str | Path, **extra) -> str:
    data = {"path": str(path)}
    data.update({k: v for k, v in extra.items() if v not in (None, "")})
    return urlencode(data)


def viewer_url(path: str | Path, *, title: str = "", return_url: str = "", source: str = "") -> str:
    return reverse("sls_document_viewer:view") + "?" + _query(path, title=title, return_url=return_url, source=source)


def download_url(path: str | Path) -> str:
    return reverse("sls_document_viewer:download") + "?" + _query(path)


def print_url(path: str | Path) -> str:
    return reverse("sls_document_viewer:print") + "?" + _query(path)


def pdf_url(path: str | Path) -> str:
    return reverse("sls_document_viewer:pdf") + "?" + _query(path)
