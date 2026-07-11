"""Canonical Context Mapping Engine for SLS Document Platform.

This module isolates Django model names from scenario keys.  Scenarios use a
stable public vocabulary (``case.number``, ``applicant.full_name`` etc.); only
this mapper knows how those values are represented by the current SLS models.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, time
from typing import Any, Dict, Iterable, Mapping

from django.utils import timezone


UK_MONTHS = ("", "січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня")


@dataclass(frozen=True)
class MappingItem:
    key: str
    value: Any
    source: str
    status: str  # mapped | default | missing


def text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def date_ua(value: Any) -> str:
    if not value:
        return ""
    if hasattr(value, "day") and hasattr(value, "month") and hasattr(value, "year"):
        return f"{value.day:02d} {UK_MONTHS[value.month]} {value.year} року"
    return text(value)


def date_iso(value: Any) -> str:
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    return text(value)


def time_ua(value: Any) -> str:
    if not value:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%H годині %M хвилин")
    return text(value)


def _client_name(client: Any) -> str:
    if not client:
        return ""
    for method_name in ("subject_name", "person_full_name"):
        method = getattr(client, method_name, None)
        if callable(method):
            try:
                value = method()
                if value:
                    return text(value)
            except Exception:
                pass
    return text(client)


def _client_address(client: Any) -> str:
    if not client:
        return ""
    if getattr(client, "client_type", "") == "company":
        return text(getattr(client, "company_address", ""))
    parts = [
        getattr(client, "registered_zip_code", ""),
        getattr(client, "registered_region", ""),
        getattr(client, "registered_district", ""),
        getattr(client, "registered_city", ""),
        f"вулиця {getattr(client, 'registered_street', '')}" if getattr(client, "registered_street", "") else "",
        f"будинок {getattr(client, 'registered_house', '')}" if getattr(client, "registered_house", "") else "",
        f"квартира {getattr(client, 'registered_apartment', '')}" if getattr(client, "registered_apartment", "") else "",
    ]
    return ", ".join(text(part) for part in parts if text(part))


def _choice_label(obj: Any, field: str) -> str:
    if not obj:
        return ""
    method = getattr(obj, f"get_{field}_display", None)
    if callable(method):
        try:
            return text(method())
        except Exception:
            pass
    return text(getattr(obj, field, ""))


def _latest_hearing(case: Any) -> Any:
    if not case:
        return None
    try:
        today = timezone.localdate()
        upcoming = case.hearings.filter(hearing_date__gte=today).order_by("hearing_date", "hearing_time").first()
        return upcoming or case.hearings.order_by("-hearing_date", "-hearing_time").first()
    except Exception:
        return None


def _participants(case: Any) -> list[Any]:
    if not case:
        return []
    try:
        return list(case.participants.all().order_by("sort_order", "id"))
    except Exception:
        return []


def _participant_phrase(participant: Any) -> str:
    status = ""
    try:
        status = participant.procedural_status_display()
    except Exception:
        status = _choice_label(participant, "procedural_status")
    try:
        name = participant.participant_name()
    except Exception:
        name = text(getattr(participant, "full_name", "") or getattr(participant, "company_name", ""))
    if not name:
        return ""
    return f"{status.lower()}: {name}" if status else name


def _case_caption(case: Any, client: Any) -> str:
    if not case:
        return ""
    role = _choice_label(case, "status")
    subject = text(getattr(case, "subject", ""))
    client_value = _client_name(client)
    parties = [_participant_phrase(item) for item in _participants(case)]
    parties = [item for item in parties if item]

    if role and client_value:
        lead = f"за участю {role.lower()} {client_value}"
    elif client_value:
        lead = f"за участю {client_value}"
    else:
        lead = ""
    body = ", ".join([part for part in [lead, *parties] if part])
    if subject:
        body = f"{body}, про {subject}" if body else f"про {subject}"
    return body


def _contract_number(contract: Any) -> str:
    if not contract:
        return ""
    method = getattr(contract, "contract_code", None)
    if callable(method):
        try:
            return text(method())
        except Exception:
            pass
    return text(getattr(contract, "contract_number", ""))


def _put(target: Dict[str, Any], report: list[MappingItem], key: str, value: Any, source: str, default: Any = "") -> None:
    if value not in (None, "", [], {}):
        target[key] = value
        report.append(MappingItem(key, value, source, "mapped"))
    elif default not in (None, "", [], {}):
        target[key] = default
        report.append(MappingItem(key, default, "default", "default"))
    else:
        target[key] = ""
        report.append(MappingItem(key, "", source, "missing"))


def build_canonical_context(
    object_type: str,
    obj: Any,
    *,
    client: Any = None,
    contract: Any = None,
    case: Any = None,
    service: Any = None,
    legacy: Mapping[str, Any] | None = None,
) -> tuple[Dict[str, Any], list[dict]]:
    """Build stable scenario context and a machine-readable mapping report."""
    legacy = dict(legacy or {})
    today = timezone.localdate()
    ctx: Dict[str, Any] = dict(legacy)
    report: list[MappingItem] = []

    hearing = _latest_hearing(case)
    role_label = _choice_label(case, "status")
    applicant_name = _client_name(client)
    applicant_address = _client_address(client)
    applicant_birth = getattr(client, "birth_date", None) if client else None

    # System and source identity.
    _put(ctx, report, "system.today", date_iso(today), "system.localdate")
    _put(ctx, report, "system.today_ua", date_ua(today), "system.localdate")
    _put(ctx, report, "document.date", date_iso(today), "system.localdate")
    _put(ctx, report, "document.date_text", date_ua(today), "system.localdate")

    # Client / applicant aliases.
    _put(ctx, report, "client.full_name", applicant_name, "client.subject_name")
    _put(ctx, report, "client.address", applicant_address, "client.registered_address")
    _put(ctx, report, "client.registered_address", applicant_address, "client.registered_address")
    _put(ctx, report, "client.birth_date", date_iso(applicant_birth), "client.birth_date")
    _put(ctx, report, "client.birth_date_text", date_ua(applicant_birth).replace(" року", ""), "client.birth_date")
    _put(ctx, report, "client.tax_number", getattr(client, "tax_number", "") if client else "", "client.tax_number")
    _put(ctx, report, "client.phone", getattr(client, "phone", "") if client else "", "client.phone")
    _put(ctx, report, "client.email", getattr(client, "email", "") if client else "", "client.email")
    _put(ctx, report, "client.e_court_status", "", "client.e_court_status")

    for suffix in ("full_name", "address", "registered_address", "birth_date", "birth_date_text", "tax_number", "phone", "email", "e_court_status"):
        ctx[f"applicant.{suffix}"] = ctx.get(f"client.{suffix}", "")
    _put(ctx, report, "applicant.role_label", role_label, "case.status_display")

    # Contract.
    _put(ctx, report, "contract.number", _contract_number(contract), "contract.contract_code")
    contract_date = getattr(contract, "contract_date", None) if contract else None
    _put(ctx, report, "contract.date", date_iso(contract_date), "contract.contract_date")
    _put(ctx, report, "contract.date_text", date_ua(contract_date).replace(" року", ""), "contract.contract_date")

    # Court case.
    _put(ctx, report, "case.code", legacy.get("case_code", ""), "case.case_code")
    _put(ctx, report, "case.number", getattr(case, "court_case_number", "") if case else "", "case.court_case_number")
    _put(ctx, report, "case.proceeding_number", getattr(case, "proceeding_number", "") if case else "", "case.proceeding_number")
    _put(ctx, report, "case.subject", getattr(case, "subject", "") if case else "", "case.subject")
    _put(ctx, report, "case.category", _choice_label(case, "category"), "case.category_display")
    _put(ctx, report, "case.client_role", getattr(case, "status", "") if case else "", "case.status")
    _put(ctx, report, "case.client_role_label", role_label, "case.status_display")
    _put(ctx, report, "case.full_caption", _case_caption(case, client), "case+participants")
    ctx["case.caption"] = ctx.get("case.full_caption", "")
    ctx["case.description"] = ctx.get("case.full_caption", "")

    # Court and judge. Address is deliberately missing if SLS has no stored value;
    # Smart Form will require a manual value instead of inventing one.
    _put(ctx, report, "court.name", getattr(case, "court_name", "") if case else "", "case.court_name")
    _put(ctx, report, "court.address", getattr(case, "court_address", "") if case else "", "case.court_address")
    _put(ctx, report, "judge.full_name", getattr(case, "judge_name", "") if case else "", "case.judge_name")

    # Scenario compatibility aliases.
    # Current scenarios were created at different stages and use both the
    # canonical vocabulary (court.name, client.full_name) and older nested
    # paths (case.court.name, case.client.full_name). Keep one source of truth
    # while exposing every supported read alias.
    alias_pairs = {
        "case.court.name": "court.name",
        "case.court_name": "court.name",
        "case.court.address": "court.address",
        "case.court_address": "court.address",
        "case.judge.full_name": "judge.full_name",
        "case.judge_name": "judge.full_name",
        "case.judge": "judge.full_name",
        "case.court_case_number": "case.number",
        "case.client.full_name": "client.full_name",
        "case.client.address": "client.address",
        "case.client.registered_address": "client.registered_address",
        "case.client.birth_date": "client.birth_date",
        "case.client.birth_date_text": "client.birth_date_text",
        "case.client.tax_number": "client.tax_number",
        "case.client.phone": "client.phone",
        "case.client.email": "client.email",
        "case.client.e_court_status": "client.e_court_status",
        "contract.client.full_name": "client.full_name",
        "contract.client.address": "client.address",
        "contract.client.registered_address": "client.registered_address",
        "contract.client.birth_date": "client.birth_date",
        "contract.client.birth_date_text": "client.birth_date_text",
        "contract.client.tax_number": "client.tax_number",
        "contract.client.phone": "client.phone",
        "contract.client.email": "client.email",
        "contract.client.e_court_status": "client.e_court_status",
    }
    for alias, canonical in alias_pairs.items():
        ctx[alias] = ctx.get(canonical, "")

    # Hearing aliases used by current and future scenarios.
    hearing_date = getattr(hearing, "hearing_date", None) if hearing else (getattr(case, "next_hearing", None) if case else None)
    hearing_time = getattr(hearing, "hearing_time", None) if hearing else None
    _put(ctx, report, "hearing.date", date_iso(hearing_date), "case.hearings/current")
    _put(ctx, report, "hearing.date_text", date_ua(hearing_date), "case.hearings/current")
    _put(ctx, report, "hearing.time", text(hearing_time), "case.hearings/current")
    _put(ctx, report, "hearing.time_text", time_ua(hearing_time), "case.hearings/current")
    for prefix in ("case.hearing", "case.next_hearing"):
        for suffix in ("date", "date_text", "time", "time_text"):
            ctx[f"{prefix}.{suffix}"] = ctx.get(f"hearing.{suffix}", "")

    # Service.
    _put(ctx, report, "service.number", legacy.get("service_number", ""), "service.service_number")
    _put(ctx, report, "service.title", getattr(service, "title", "") if service else "", "service.title")
    _put(ctx, report, "service.description", getattr(service, "description", "") if service else "", "service.description")

    # Representative/bureau canonical defaults. Order data remains manual until
    # it is represented by a dedicated SLS model.
    defaults = {
        "representative.role_label": f"Представник {role_label.lower()}" if role_label else "Представник",
        "representative.full_name": "Станько Юрій Петрович",
        "representative.address": "80300, Львівська область, місто Жовква, площа Вічева, будинок 15, квартира 2",
        "representative.order_series": "ВС",
        "representative.tax_number": "3154307710",
        "representative.phone": "+38 093 64 65 607",
        "representative.email_primary": "yurastanko@ukr.net",
        "representative.email_secondary": "stankolawyer@gmail.com",
        "representative.e_court_status": "зареєстровано Електронний кабінет в підсистемі Електронний суд ЄСІТС",
    }
    for key, value in defaults.items():
        _put(ctx, report, key, value, "bureau.defaults")
    _put(ctx, report, "representative.order_number", "", "order.number")
    _put(ctx, report, "representative.order_date_text", "", "order.date")

    # Backward-compatible legacy aliases.
    ctx.update({
        "client_full_name": ctx.get("client.full_name", ""),
        "client_address": ctx.get("client.address", ""),
        "client_phone": ctx.get("client.phone", ""),
        "client_email": ctx.get("client.email", ""),
        "client_identifier": ctx.get("client.tax_number", ""),
        "contract_number": ctx.get("contract.number", ""),
        "contract_date": ctx.get("contract.date_text", ""),
        "case_number": ctx.get("case.number", ""),
        "case_subject": ctx.get("case.subject", ""),
        "court_name": ctx.get("court.name", ""),
        "judge_name": ctx.get("judge.full_name", ""),
        "service_number": ctx.get("service.number", ""),
        "service_title": ctx.get("service.title", ""),
        "service_description": ctx.get("service.description", ""),
    })

    return ctx, [asdict(item) for item in report]
