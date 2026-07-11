"""Compatibility wrapper.

The canonical implementation now lives in sls_document_engine.template_engine.
Keep this module so existing imports from sls_document_studio continue to work.
"""
from sls_document_engine.template_engine import *  # noqa: F401,F403
