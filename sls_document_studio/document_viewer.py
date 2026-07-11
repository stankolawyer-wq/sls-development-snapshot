"""Compatibility wrapper for legacy SLS Document Studio viewer helpers."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from sls_document_engine.viewer_service import (
    resolve_document_path,
    docx_basic_html,
    viewer_url,
    download_url,
    print_url,
    pdf_url,
)
from sls_document_engine.pdf_generator import generate_pdf


def convert_docx_to_pdf(docx_path: Path) -> Optional[Path]:
    return generate_pdf(docx_path)


def viewer_query(path: Path) -> str:
    from urllib.parse import quote
    return "path=" + quote(str(path))
