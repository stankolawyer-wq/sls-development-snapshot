"""Canonical SLS data/context provider for Document Engine.

This module is the single place where Document Engine knows how to read data
from Clients, Contracts, Cases and Legal Services. Legacy studio code re-exports
these functions for backward compatibility.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from django.conf import settings
from django.utils import timezone

from .scenario_engine import get_scenario
from .metadata_engine import render_output_title, storage_subfolder
from .template_engine import render_docx_template, safe

SOURCE_TYPE_CHOICES = [
    ("case", "Судова справа"),
    ("contract", "Договір"),
    ("client", "Досьє клієнта"),
    ("service", "Разова послуга"),
]

BUREAU_DEFAULTS = {
    "delivery_post": "80300, Львівська область, місто Жовква, площа Вічева, буд. 15, кв.2; Одержувач: Адвокатське бюро Юрія Станька.",
    "delivery_email": "yurastanko@ukr.net або stankolawyer@gmail.com",
}

UK_MONTHS = ["", "січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]


def format_date_ua(value: Any) -> str:
    if not value:
        return ""
    if hasattr(value, "day") and hasattr(value, "month") and hasattr(value, "year"):
        return f"{value.day:02d} {UK_MONTHS[value.month]} {value.year} року"
    text = str(value).strip()
    return text.replace(" року року", " року")


def iso_date(value: Any) -> str:
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    return str(value or "")


def format_input_date_ua(value: str) -> str:
    if not value:
        return format_date_ua(timezone.localdate())
    try:
        import datetime
        y, m, d = [int(x) for x in value.split("-")]
        return format_date_ua(datetime.date(y, m, d))
    except Exception:
        return value


def clean_filename(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*]+', "-", name or "document")
    name = re.sub(r"\s+", " ", name).strip()
    return name[:120]


def client_name(client) -> str:
    if not client:
        return ""
    for attr in ("subject_name", "person_full_name"):
        fn = getattr(client, attr, None)
        if callable(fn):
            try:
                val = fn()
                if val:
                    return str(val).strip()
            except Exception:
                pass
    return str(client).strip()


def client_address(client) -> str:
    if not client:
        return ""
    if getattr(client, "client_type", "") == "company" and getattr(client, "company_address", ""):
        return safe(getattr(client, "company_address", ""))
    parts = [
        getattr(client, "registered_zip_code", ""),
        getattr(client, "registered_region", ""),
        getattr(client, "registered_district", ""),
        getattr(client, "registered_city", ""),
        f"вулиця {getattr(client, 'registered_street', '')}" if getattr(client, "registered_street", "") else "",
        f"будинок {getattr(client, 'registered_house', '')}" if getattr(client, "registered_house", "") else "",
        f"квартира {getattr(client, 'registered_apartment', '')}" if getattr(client, "registered_apartment", "") else "",
    ]
    return ", ".join([safe(p) for p in parts if safe(p)])


def contract_code(contract) -> str:
    if not contract:
        return ""
    fn = getattr(contract, "contract_code", None)
    if callable(fn):
        try:
            return safe(fn())
        except Exception:
            pass
    return safe(getattr(contract, "contract_number", ""))


def get_model(object_type: str):
    if object_type == "case":
        from cases.models import Case
        return Case
    if object_type == "contract":
        from contracts.models import Contract
        return Contract
    if object_type == "client":
        from clients.models import Client
        return Client
    if object_type == "service":
        from legal_services.models import LegalService
        return LegalService
    raise ValueError(f"Unknown source type: {object_type}")


def get_source(object_type: str, object_id: Any):
    if not object_type or not object_id:
        return None
    try:
        return get_model(object_type).objects.get(pk=object_id)
    except Exception:
        return None


def related_client_contract(object_type: str, obj: Any):
    client = None
    contract = None
    case = None
    service = None
    if not obj:
        return client, contract, case, service
    if object_type == "case":
        case = obj
        client = getattr(obj, "client", None)
        contract = getattr(obj, "contract", None)
        if not contract and client is not None:
            try:
                contract = client.contracts.order_by("-contract_date", "-id").first()
            except Exception:
                pass
    elif object_type == "contract":
        contract = obj
        client = getattr(obj, "client", None)
    elif object_type == "client":
        client = obj
        try:
            contract = client.contracts.order_by("-contract_date", "-id").first()
        except Exception:
            pass
    elif object_type == "service":
        service = obj
        client = getattr(obj, "client", None)
        try:
            contract = getattr(service, "contract", None) or (client.contracts.order_by("-contract_date", "-id").first() if client else None)
        except Exception:
            pass
    return client, contract, case, service


def source_label(object_type: str, obj: Any) -> str:
    if not obj:
        return ""
    client, contract, case, service = related_client_contract(object_type, obj)
    if object_type == "case":
        parts = []
        try:
            parts.append(obj.case_code())
        except Exception:
            pass
        parts.extend([getattr(obj, "court_case_number", ""), client_name(client), getattr(obj, "subject", "")])
        return " | ".join([safe(p) for p in parts if safe(p)])
    if object_type == "contract":
        return " | ".join([p for p in [contract_code(obj), format_date_ua(getattr(obj, "contract_date", None)), client_name(client)] if p])
    if object_type == "client":
        try:
            dossier = obj.dossier_number()
        except Exception:
            dossier = safe(getattr(obj, "client_number", ""))
        return " | ".join([p for p in [dossier, client_name(obj), safe(getattr(obj, "phone", ""))] if p])
    if object_type == "service":
        return " | ".join([p for p in [f"П-{getattr(obj, 'service_number', 0):04d}", client_name(client), safe(getattr(obj, "title", ""))] if p])
    return str(obj)


def build_context(object_type: str, obj: Any) -> Dict[str, str]:
    today = timezone.localdate()
    data: Dict[str, str] = {
        "document_date": iso_date(today),
        "document_date_ua": format_date_ua(today),
        "delivery_post": BUREAU_DEFAULTS["delivery_post"],
        "delivery_email": BUREAU_DEFAULTS["delivery_email"],
        "include_order": "on",
        "include_certificate": "on",
        "include_contract_copy": "",
    }
    client, contract, case, service = related_client_contract(object_type, obj)

    if client:
        data.update({
            "client_full_name": client_name(client),
            "client_address": client_address(client),
            "client_phone": safe(getattr(client, "phone", "")),
            "client_email": safe(getattr(client, "email", "")),
            "client_identifier": safe(getattr(client, "tax_number", "") or getattr(client, "company_edrpou", "")),
        })
    if contract:
        data.update({
            "contract_number": contract_code(contract),
            "contract_date": format_date_ua(getattr(contract, "contract_date", None)).replace(" року", ""),
        })
    if case:
        data.update({
            "case_code": safe(case.case_code() if hasattr(case, "case_code") else ""),
            "case_number": safe(getattr(case, "court_case_number", "")),
            "case_subject": safe(getattr(case, "subject", "")),
            "court_name": safe(getattr(case, "court_name", "")),
            "judge_name": safe(getattr(case, "judge_name", "")),
        })
        if not data.get("request_facts"):
            pieces = []
            if data.get("court_name") or data.get("case_number"):
                pieces.append(f"У провадженні {data.get('court_name', 'суду')} перебуває справа № {data.get('case_number', '')} {('щодо ' + data.get('case_subject')) if data.get('case_subject') else ''}.".strip())
            data["request_facts"] = "\n".join([p for p in pieces if p])
    if service:
        data.update({
            "service_number": f"П-{getattr(service, 'service_number', 0):04d}",
            "service_title": safe(getattr(service, "title", "")),
            "service_description": safe(getattr(service, "description", "")),
        })
        if not data.get("request_facts"):
            data["request_facts"] = safe(getattr(service, "description", ""))

    data["outgoing_number"] = outgoing_number(data, object_type, obj)
    data["order_date"] = data.get("document_date_ua", "")
    return data


def outgoing_number(data: Dict[str, str], object_type: str, obj: Any) -> str:
    name = data.get("client_full_name") or "Клієнт"
    letter = (name.strip()[:1] or "S").upper()
    base = data.get("contract_number") or data.get("service_number") or data.get("case_code") or safe(getattr(obj, "pk", "")) or "0000"
    base = base.replace("№", "").replace(" ", "")
    return f"{letter}/{base}-1"


def source_blob(object_type: str, obj: Any) -> str:
    ctx = build_context(object_type, obj)
    return " ".join([source_label(object_type, obj), " ".join([safe(v) for v in ctx.values()])]).lower()


def search_sources(object_type: str, query: str = "", limit: int = 40) -> List[Dict[str, Any]]:
    try:
        model = get_model(object_type)
    except Exception:
        return []
    qs = model.objects.all()
    try:
        if object_type in {"case", "contract", "service"}:
            qs = qs.select_related("client")
        if object_type == "case":
            qs = qs.select_related("contract", "intake")
    except Exception:
        pass
    candidates = list(qs[:700])
    tokens = [t.lower() for t in re.split(r"\s+", query or "") if t.strip()]
    if tokens:
        candidates = [obj for obj in candidates if all(token in source_blob(object_type, obj) for token in tokens)]
    return [{"object_type": object_type, "object_id": obj.pk, "label": source_label(object_type, obj), "obj": obj} for obj in candidates[:limit]]


def merge_data(initial: Dict[str, str], post_data: Dict[str, Any]) -> Dict[str, str]:
    data = dict(initial)
    for key, value in post_data.items():
        if key in {"csrfmiddlewaretoken", "action", "object_type", "object_id"}:
            continue
        if isinstance(value, list):
            value = "\n".join(value)
        data[key] = safe(value)
    for checkbox in ["include_order", "include_certificate", "include_contract_copy"]:
        data[checkbox] = "on" if post_data.get(checkbox) else ""
    data["document_date_ua"] = format_input_date_ua(data.get("document_date"))
    return data


def output_folder(object_type: str, obj: Any, metadata: Dict[str, Any] | None = None) -> Path:
    """Resolve target folder declaratively from document metadata.

    Existing SLS folder conventions remain defaults, so Sprint 5.2B does not
    change current user-visible storage unless a scenario explicitly overrides
    it.
    """
    metadata = metadata or {}
    storage = metadata.get("storage", {}) if isinstance(metadata, dict) else {}
    if obj and getattr(obj, "folder_path", ""):
        base = Path(getattr(obj, "folder_path"))
        folder = base / storage_subfolder(metadata, object_type)
    else:
        fallback = str(storage.get("fallback_folder") or "generated_documents")
        folder = Path(settings.BASE_DIR) / fallback
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def template_path_for(scenario_code: str) -> Path:
    """Resolve the one canonical template declared by the scenario."""
    scenario = get_scenario(scenario_code)
    filename = str(scenario["template"]).replace("\\", "/").lstrip("/")
    path = Path(settings.BASE_DIR) / "document_scenarios" / filename
    if not path.is_file():
        raise FileNotFoundError(f"Canonical DOCX template not found: {path}")
    return path


def render_docx(scenario_code: str, data: Dict[str, str], object_type: str, obj: Any, preview: bool = False) -> Path:
    scenario = get_scenario(scenario_code)
    metadata = scenario.get("metadata", scenario)
    title = render_output_title(metadata, data)
    folder = output_folder(object_type, obj, metadata)
    if preview:
        preview_name = str(metadata.get("storage", {}).get("preview_subfolder") or "_preview")
        folder = folder / preview_name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{clean_filename(title)}.docx"
    overwrite = bool(metadata.get("storage", {}).get("overwrite", True))
    if path.exists() and not overwrite:
        index = 2
        base = path.stem
        while path.exists():
            path = folder / f"{base}_v{index}.docx"
            index += 1
    render_docx_template(template_path_for(scenario_code), path, data, scenario_code)
    return path


def canonical_context(object_type: str, obj: Any) -> Dict[str, Any]:
    """Return the stable public context used by all document scenarios.

    Sprint 5.4 delegates model-specific mapping to Context Mapping Engine.  The
    report is stored under ``_mapping_report`` for diagnostics and never
    rendered unless a scenario explicitly asks for it.
    """
    from .context_mapping import build_canonical_context

    legacy = build_context(object_type, obj)
    client, contract, case, service = related_client_contract(object_type, obj)
    context, report = build_canonical_context(
        object_type,
        obj,
        client=client,
        contract=contract,
        case=case,
        service=service,
        legacy=legacy,
    )
    context["_mapping_report"] = report
    return context

def apply_scenario_autofill(scenario_code: str, object_type: str, obj: Any) -> Dict[str, Any]:
    from .scenario_engine import get_scenario, iter_fields, value_at

    scenario = get_scenario(scenario_code)
    source = canonical_context(object_type, obj)
    result: Dict[str, Any] = {}
    for field in iter_fields(scenario):
        key = field["key"]
        candidates = field.get("autofill", [])
        if isinstance(candidates, str):
            candidates = [candidates]
        value = None
        for path in candidates:
            candidate = value_at(source, str(path), None)
            if candidate not in (None, "", [], {}):
                value = candidate
                break
        if value is None:
            value = source.get(key)
        if value in (None, "", [], {}):
            value = field.get("default", field.get("initial", ""))
        result[key] = value
    # Keep all canonical values available to computed render rules.
    result.update({k: v for k, v in source.items() if k not in result})
    return result


def merge_scenario_data(scenario_code: str, initial: Dict[str, Any], post_data: Any) -> Dict[str, Any]:
    """Merge POST data according to scenario field types, including repeaters."""
    import json
    from .scenario_engine import get_scenario, iter_fields

    scenario = get_scenario(scenario_code)
    data: Dict[str, Any] = dict(initial)
    for field in iter_fields(scenario):
        key = field["key"]
        field_type = field.get("type", "text")
        if field_type in {"boolean", "checkbox"}:
            data[key] = bool(post_data.get(key))
        elif field_type == "multiselect":
            try:
                data[key] = post_data.getlist(key)
            except Exception:
                data[key] = post_data.get(key, [])
        elif field_type == "repeater":
            raw = post_data.get(key, "[]")
            try:
                data[key] = json.loads(raw) if isinstance(raw, str) else raw
            except Exception:
                data[key] = []
        elif key in post_data:
            data[key] = post_data.get(key)
    if data.get("document_date"):
        data["document_date_ua"] = format_input_date_ua(str(data["document_date"]))
        data["system.today_ua"] = data["document_date_ua"]
    return data
