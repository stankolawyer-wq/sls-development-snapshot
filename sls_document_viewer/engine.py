"""Compatibility wrapper.

The canonical global viewer implementation now lives in
sls_document_engine.viewer_service. This module is kept so existing imports and
URLs remain stable.
"""
from sls_document_engine.viewer_service import *  # noqa: F401,F403
