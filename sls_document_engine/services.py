"""Public service facade for SLS Document Engine.

This is the stable import surface for document-related modules. New code should
import from here instead of importing directly from `sls_document_studio` or
`sls_document_viewer`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

from .docx_generator import generate_docx_from_template
from .pdf_generator import generate_pdf
from .viewer_service import viewer_url, download_url, print_url, pdf_url, resolve_document_path
from .metadata_engine import (
    action_enabled,
    output_enabled,
    user_can,
    definition_manifest,
)
from .context_provider import (
    SOURCE_TYPE_CHOICES,
    build_context,
    get_source,
    merge_data,
    render_docx,
    search_sources,
    source_label,
)


def render_template_to_docx(template_path: str | Path, output_path: str | Path, data: Dict[str, str], scenario_code: str) -> Path:
    return generate_docx_from_template(template_path, output_path, data, scenario_code)


def ensure_pdf(document_path: str | Path, *, force: bool = False) -> Optional[Path]:
    return generate_pdf(document_path, force=force)


def document_viewer_urls(document_path: str | Path, *, title: str = "", return_url: str = "", source: str = "") -> dict:
    return {
        "viewer_url": viewer_url(document_path, title=title, return_url=return_url, source=source),
        "download_url": download_url(document_path),
        "print_url": print_url(document_path),
        "pdf_url": pdf_url(document_path),
    }
