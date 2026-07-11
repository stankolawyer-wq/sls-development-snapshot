"""PDF generation service for SLS Document Engine."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from .viewer_service import convert_to_pdf


def generate_pdf(document_path: str | Path, *, force: bool = False) -> Optional[Path]:
    """Convert DOCX/DOC/PDF input to PDF preview file.

    Returns the original path for PDF files, cached PDF path for office files,
    or None when conversion is unavailable.
    """
    path = Path(document_path)
    return convert_to_pdf(path, force=force)
