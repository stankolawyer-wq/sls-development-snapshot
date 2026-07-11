"""Print URL helpers for SLS Document Engine."""
from __future__ import annotations

from pathlib import Path

from .viewer_service import print_url, pdf_url


def get_print_url(document_path: str | Path) -> str:
    return print_url(document_path)


def get_pdf_url(document_path: str | Path) -> str:
    return pdf_url(document_path)
