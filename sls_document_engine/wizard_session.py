"""Small namespaced Django-session helper for Wizard continuity."""
from __future__ import annotations
from typing import Any
KEY="sls_document_engine.wizard"
def get_wizard_session(request)->dict[str,Any]: return dict(request.session.get(KEY) or {})
def set_wizard_session(request,payload:dict[str,Any])->None:
    request.session[KEY]=payload; request.session.modified=True
def clear_wizard_session(request)->None:
    request.session.pop(KEY,None); request.session.modified=True
