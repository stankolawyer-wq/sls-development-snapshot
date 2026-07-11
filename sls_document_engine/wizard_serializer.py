"""Serialization boundary for Enterprise Scenario Wizard."""
from __future__ import annotations
import copy, re
from typing import Any, Mapping
from .docx_marker_service import normalize_marker

ALLOWED_SOURCES={"case","client","contract","service","manual","computed","system"}
ALLOWED_STATUSES={"mapped","manual","computed","unmapped"}

def _text(v:Any)->str: return str(v or "").strip()
def _bool(v:Any, default=False)->bool:
    if isinstance(v,bool): return v
    if v is None:return default
    return str(v).lower() in {"1","true","yes","on","так"}

def serialize_wizard_payload(payload: Mapping[str,Any], base: Mapping[str,Any]|None=None)->dict[str,Any]:
    """Convert browser state into portable scenario JSON without runtime aliases."""
    data=copy.deepcopy(dict(base or {}))
    for key in ("metadata","definition","title","description","category","template","output_title","source_types"):
        data.pop(key,None)
    code=_text(payload.get("code")).lower().replace(" ","_")
    document=dict(data.get("document",{})); incoming=dict(payload.get("document") or {})
    document.update({
        "id":_text(incoming.get("id") or code), "title":_text(incoming.get("title")),
        "category":_text(incoming.get("category") or "Інше"), "description":_text(incoming.get("description")),
        "version":_text(incoming.get("version") or "1.0"), "template":_text(incoming.get("template")).replace("\\","/"),
        "output_title":_text(incoming.get("output_title") or incoming.get("title")),
        "language":_text(incoming.get("language") or "uk"), "jurisdiction":_text(incoming.get("jurisdiction") or "UA"),
        "status":_text(incoming.get("status") or "draft"),
        "author":_text(incoming.get("author") or "Адвокатське бюро Юрія Станька"),
        "tags":[_text(x) for x in incoming.get("tags",[]) if _text(x)],
    })
    source_in=dict(payload.get("sources") or {}); allowed=[x for x in source_in.get("allowed",[]) if x in ALLOWED_SOURCES and x not in {"manual","computed","system"}]
    if not allowed: allowed=["case"]
    priority=[x for x in source_in.get("priority",[]) if x in ALLOWED_SOURCES]
    if not priority: priority=[*allowed,"manual"]
    groups=[]
    for gi,g in enumerate(payload.get("groups") or []):
        if not isinstance(g,Mapping): continue
        fields=[]
        for fi,f in enumerate(g.get("fields") or []):
            if not isinstance(f,Mapping):continue
            key=_text(f.get("key") or f.get("name"));
            if not key: continue
            fields.append({"key":key,"name":key,"label":_text(f.get("label") or key),"type":_text(f.get("type") or "text"),
              "required":_bool(f.get("required")),"editable":_bool(f.get("editable"),True),"marker":"{{"+normalize_marker(f.get("marker") or key)+"}}",
              "autofill":[_text(x) for x in (f.get("autofill") or []) if _text(x)],"visible_if":_text(f.get("visible_if")),
              "readonly_when_autofilled":_bool(f.get("readonly_when_autofilled")),"validation":dict(f.get("validation") or {})})
        gkey=_text(g.get("key")) or f"group_{gi+1}"
        groups.append({"key":gkey,"title":_text(g.get("title") or gkey),"description":_text(g.get("description")),"visible_if":_text(g.get("visible_if")),"fields":fields})
    scalars={}
    for row in payload.get("mappings") or []:
        if not isinstance(row,Mapping):continue
        marker=normalize_marker(row.get("marker")); status=_text(row.get("status") or "unmapped")
        if not marker or status not in ALLOWED_STATUSES or status=="unmapped":continue
        source=_text(row.get("source") or ("manual" if status=="manual" else "computed" if status=="computed" else "unknown"))
        field=_text(row.get("field"))
        scalars["{{"+marker+"}}"]={"status":status,"source":source,"field":field,"transform":_text(row.get("transform")),"type":_text(row.get("value_type") or "text"),"required":_bool(row.get("required"))}
    render=dict(data.get("render",{})); render.update({"scalars":scalars,"computed":list(payload.get("computed") or render.get("computed") or []),"blocks":list(render.get("blocks") or []),"conditionals":list(render.get("conditionals") or [])})
    data.update({"code":code,"schema":"1.0","document":document,"sources":{"allowed":allowed,"required":_bool(source_in.get("required")),"priority":priority,"allow_manual":_bool(source_in.get("allow_manual"),True)},"groups":groups,"render":render})
    data.setdefault("validation",{"rules":[]}); data.setdefault("ui",{"menu_title":document["title"],"submit_label":"Згенерувати фінальний DOCX","show_metadata":False,"show_source_summary":True})
    data.setdefault("output",{"formats":["docx","pdf"],"primary":"docx","auto_pdf":True,"viewer":True,"print":True,"download_docx":True,"download_pdf":True,"open_after_generate":True})
    data.setdefault("storage",{"strategy":"source_generated_documents","fallback_folder":"generated_documents","preview_subfolder":"_preview","overwrite":False})
    data.setdefault("workflow",{"actions":["preview","save_docx"],"default_action":"save_docx","require_validation":True})
    data.setdefault("permissions",{"roles":[],"actions":{},"deny_by_default":False}); data.setdefault("history",{"enabled":True,"save_versions":True,"audit":True,"retain":0}); data.setdefault("ai",{"enabled":False})
    return data

def wizard_state(definition: Mapping[str,Any], mapping_plan: Mapping[str,Any], marker_report: Mapping[str,Any])->dict[str,Any]:
    rows=[]
    for e in mapping_plan.get("entries",[]) or []:
        rows.append({k:e.get(k) for k in ("marker","status","source","field","transform","value_type","required","editable","label","candidates")})
    return {"code":definition.get("code","")+"","document":copy.deepcopy(definition.get("document",{})),"sources":copy.deepcopy(definition.get("sources",{})),"groups":copy.deepcopy(definition.get("groups",[])),"mappings":rows,"marker_report":copy.deepcopy(marker_report),"mapping_plan":copy.deepcopy(mapping_plan)}
