"""Compatibility wrapper for the public /sls-viewer/ URLs.

All real logic lives in sls_document_engine.views. Keeping these names prevents
URL breakage while the internal document architecture is consolidated.
"""
from sls_document_engine.views import (  # noqa: F401
    view_document,
    pdf_document,
    download_document,
    print_document,
)
