from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from django.conf import settings
from django.core.exceptions import FieldError
from django.db.models import Q
from django.template import Context, Template
from django.utils import timezone
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

from .models import DocumentBuild, DocumentScenario, DocumentTemplate
from .services import (
    bureau_context,
    document_builder_context,
    document_builder_object_label,
    document_builder_object_type,
    document_builder_output_folder,
    format_date_ua,
    render_string_template,
    safe_document_filename,
    today_context,
)
from .smart_merge import render_docx_template


SOURCE_MODELS = {
    "case": ("cases.models", "Case"),
    "service": ("legal_services.models", "LegalService"),
    "client": ("clients.models", "Client"),
    "contract": ("contracts.models", "Contract"),
    "intake": ("intakes.models", "Intake"),
}

SOURCE_TYPE_LABELS = {
    "case": "Судова справа",
    "service": "Разова послуга",
    "client": "Досьє клієнта",
    "contract": "Договір",
    "intake": "Звернення / консультація",
}

COURT_ADDRESS_DEFAULTS = {
    "жовківський районний суд львівської області": "80300, Львівська область, місто Жовква, вулиця Героїв України, 3 а",
}


def get_source_choices():
    return [(key, SOURCE_TYPE_LABELS[key]) for key in SOURCE_MODELS.keys()]


def source_type_label(object_type: str) -> str:
    return SOURCE_TYPE_LABELS.get(object_type, object_type or "")


def import_model(module_name: str, class_name: str):
    module = __import__(module_name, fromlist=[class_name])
    return getattr(module, class_name)


def _safe_call(obj: Any, method_name: str, fallback: str = "") -> str:
    if not obj:
        return fallback
    try:
        method = getattr(obj, method_name, None)
        if callable(method):
            value = method()
            return str(value or "")
    except Exception:
        pass
    return fallback


def _choice_display(obj: Any, field_name: str) -> str:
    try:
        method = getattr(obj, f"get_{field_name}_display")
        return str(method() or "")
    except Exception:
        return str(getattr(obj, field_name, "") or "")


def _first_value(*values: Any) -> str:
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return ""


def _has_field(model, name: str) -> bool:
    try:
        model._meta.get_field(name)
        return True
    except Exception:
        return False


def _filter_if_possible(qs, *lookups: Q):
    query = Q()
    for lookup in lookups:
        query |= lookup
    try:
        return qs.filter(query).distinct()
    except (FieldError, Exception):
        return qs.none()


def _client_name(client) -> str:
    return _safe_call(client, "subject_name", str(client) if client else "")


def _client_registered_address(client) -> str:
    if not client:
        return ""
    try:
        from .services import client_address
        return client_address(client)
    except Exception:
        parts = [
            getattr(client, "registered_zip_code", ""),
            getattr(client, "registered_region", ""),
            getattr(client, "registered_district", ""),
            getattr(client, "registered_city", ""),
            f"вулиця {getattr(client, 'registered_street', '')}" if getattr(client, "registered_street", "") else "",
            f"будинок {getattr(client, 'registered_house', '')}" if getattr(client, "registered_house", "") else "",
            f"квартира {getattr(client, 'registered_apartment', '')}" if getattr(client, "registered_apartment", "") else "",
        ]
        return ", ".join([p for p in parts if p])


def source_object_label(object_type: str, obj: Any) -> str:
    if not obj:
        return ""
    if object_type == "case":
        code = _safe_call(obj, "case_code")
        client = getattr(obj, "client", None)
        client_name = _client_name(client)
        subject = getattr(obj, "subject", "") or ""
        court_no = getattr(obj, "court_case_number", "") or ""
        contract = getattr(obj, "contract", None)
        contract_code = _safe_call(contract, "contract_code", "") if contract else ""
        status = _choice_display(obj, "status")
        parts = [p for p in [code, court_no, contract_code, client_name, status, subject] if p]
        return " | ".join(parts) or str(obj)
    if object_type == "service":
        service_no = getattr(obj, "service_number", None)
        code = f"П-{service_no:04d}" if service_no else ""
        client = getattr(obj, "client", None)
        client_name = _client_name(client)
        title = getattr(obj, "title", "") or ""
        parts = [p for p in [code, client_name, title] if p]
        return " | ".join(parts) or str(obj)
    if object_type == "client":
        dossier = _safe_call(obj, "dossier_number")
        name = _client_name(obj)
        phone = getattr(obj, "phone", "") or ""
        parts = [p for p in [dossier, name, phone] if p]
        return " | ".join(parts) or str(obj)
    if object_type == "contract":
        code = _safe_call(obj, "contract_code")
        client = getattr(obj, "client", None)
        client_name = _client_name(client)
        date = format_date_ua(getattr(obj, "contract_date", None))
        parts = [p for p in [code, date, client_name] if p]
        return " | ".join(parts) or str(obj)
    if object_type == "intake":
        code = _safe_call(obj, "code")
        title = getattr(obj, "title", "") or ""
        person = _safe_call(obj, "person_full_name")
        parts = [p for p in [code, person, title] if p]
        return " | ".join(parts) or str(obj)
    return str(obj)


def _source_search_blob(object_type: str, obj: Any) -> str:
    try:
        ctx = document_builder_context(obj)
    except Exception:
        ctx = {}
    values = [source_object_label(object_type, obj), str(obj)]
    for key in [
        "client_full_name", "client_phone", "client_identifier", "client_dossier_number",
        "contract_code", "contract_number", "contract_date", "service_code", "service_title",
        "intake_code", "intake_title", "case_code", "court_case_number", "court_name",
        "judge_name", "case_subject", "subject", "plaintiff_full_name", "defendant_full_name",
    ]:
        if ctx.get(key):
            values.append(str(ctx[key]))
    return " ".join(values).lower()


def search_source_objects(object_type: str, query: str = "", limit: int = 25) -> List[Dict[str, Any]]:
    """Пошук джерел для SLS Document Builder.

    Робить двоступеневий пошук: спочатку через ORM по основних полях, а потім
    безпечний Python-фільтр по уніфікованому label/context. Це важливо для SLS,
    бо моделі розвиваються, і Document Builder не повинен ламатись через одну
    змінену назву поля.
    """
    model_info = SOURCE_MODELS.get(object_type)
    if not model_info:
        return []
    model = import_model(*model_info)
    qs = model.objects.all()
    q = (query or "").strip()

    try:
        if hasattr(qs, "select_related"):
            if object_type in {"case", "service", "contract", "intake"}:
                related = []
                for field in ["client", "contract", "intake"]:
                    if _has_field(model, field):
                        related.append(field)
                if related:
                    qs = qs.select_related(*related)
    except Exception:
        pass

    if q:
        tokens = [t.lower() for t in re.split(r"\s+", q) if t.strip()]
        # Не покладаємось тільки на ORM: беремо розумну вибірку і фільтруємо label/context.
        try:
            candidates = list(qs[:300])
        except Exception:
            candidates = []
        filtered = []
        for obj in candidates:
            blob = _source_search_blob(object_type, obj)
            if all(token in blob for token in tokens):
                filtered.append(obj)
        objects = filtered[:limit]
    else:
        try:
            objects = list(qs[:limit])
        except Exception:
            objects = []

    return [
        {
            "object_type": object_type,
            "object_id": obj.pk,
            "type_label": source_type_label(object_type),
            "label": source_object_label(object_type, obj),
            "obj": obj,
        }
        for obj in objects
    ]


def get_source_object(object_type: str, object_id: Any):
    if not object_type or not object_id:
        return None
    model_info = SOURCE_MODELS.get(object_type)
    if not model_info:
        return None
    model = import_model(*model_info)
    try:
        return model.objects.get(pk=object_id)
    except Exception:
        return None


def split_lines(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^\s*[-–—•\d\.\)]+\s*", "", line).strip()
        if line:
            lines.append(line)
    return lines


def value_from_context(default_from: str, context: Dict[str, Any]) -> str:
    if not default_from:
        return ""
    return str(context.get(default_from, "") or "")


def _client_from_source(source_obj):
    if not source_obj:
        return None
    model_name = source_obj.__class__.__name__.lower()
    if model_name == "client":
        return source_obj
    return getattr(source_obj, "client", None) or getattr(getattr(source_obj, "contract", None), "client", None) or getattr(getattr(source_obj, "intake", None), "client", None)


def _contract_from_source(source_obj):
    if not source_obj:
        return None
    model_name = source_obj.__class__.__name__.lower()
    if model_name == "contract":
        return source_obj
    return getattr(source_obj, "contract", None)


def _source_base_code(source_obj, context: Dict[str, Any]) -> str:
    contract = _contract_from_source(source_obj)
    if contract and hasattr(contract, "contract_code"):
        return contract.contract_code()
    model_name = source_obj.__class__.__name__.lower() if source_obj else ""
    if model_name == "legalservice":
        return context.get("service_code") or ""
    if model_name == "case":
        return context.get("contract_code") or context.get("service_code") or context.get("case_code") or ""
    if model_name == "intake":
        return context.get("intake_code") or ""
    if model_name == "client":
        return context.get("client_dossier_number") or ""
    return context.get("contract_code") or context.get("service_code") or context.get("case_code") or ""


def _surname_letter(full_name: str) -> str:
    full_name = (full_name or "").strip()
    if not full_name:
        return "К"
    return full_name.split()[0][:1].upper() or "К"


def generate_outgoing_number(source_obj=None, context: Optional[Dict[str, Any]] = None) -> str:
    context = context or (document_builder_context(source_obj) if source_obj else {})
    client_name = context.get("client_full_name") or context.get("plaintiff_full_name") or context.get("intake_person_full_name") or "Клієнт"
    first_letter = _surname_letter(client_name)
    base_code = _source_base_code(source_obj, context).replace("№", "").strip() or "0000"
    base_code = re.sub(r"\s+", "", base_code)
    return f"{first_letter}/{base_code}-1"


def _court_address_from_name(court_name: str) -> str:
    name = (court_name or "").strip().lower()
    for key, address in COURT_ADDRESS_DEFAULTS.items():
        if key in name:
            return address
    return ""


def _case_context_text(context: Dict[str, Any]) -> str:
    court = context.get("court_name") or "суді"
    judge = context.get("judge_name") or ""
    court_case = context.get("court_case_number") or ""
    subject = context.get("case_subject") or context.get("subject") or ""
    plaintiff = context.get("plaintiff_full_name") or ""
    defendant = context.get("defendant_full_name") or ""
    third = context.get("third_party_full_name") or ""
    parts = []
    if judge:
        parts.append(f"на розгляді у судді {court} {judge} знаходиться")
    else:
        parts.append(f"на розгляді у {court} знаходиться")
    if court_case:
        parts.append(f"справа № {court_case}")
    else:
        parts.append("судова справа")
    if plaintiff or defendant:
        side = ""
        if plaintiff and defendant:
            side = f" за позовом {plaintiff} до {defendant}"
        elif plaintiff:
            side = f" за участю {plaintiff}"
        elif defendant:
            side = f" за участю {defendant}"
        if third:
            side += f", третя особа: {third}"
        parts.append(side)
    if subject:
        parts.append(f" про {subject}" if not str(subject).lower().startswith("про ") else f" {subject}")
    return "".join(parts).strip() + "."


def _contract_phrase(context: Dict[str, Any]) -> str:
    client = context.get("client_full_name") or context.get("plaintiff_full_name") or "Клієнтом"
    code = context.get("contract_number") or context.get("contract_code") or ""
    date = context.get("contract_date_text") or context.get("contract_date") or ""
    if code and date:
        return f"з {client} договору № {code} від {date} про надання правової допомоги"
    if code:
        return f"з {client} договору № {code} про надання правової допомоги"
    return f"з {client} договору про надання правової допомоги"


def _ensure_party_fallbacks(context: Dict[str, Any], source_obj=None):
    # Для процесуальних документів клієнт підставляється в роль за статусом справи.
    # Якщо статус не заповнений або не розпізнаний — у позовах SLS за замовчуванням клієнт = позивач.
    model_name = source_obj.__class__.__name__.lower() if source_obj else ""
    if not context.get("plaintiff_full_name") and context.get("client_full_name"):
        if model_name != "case" or getattr(source_obj, "status", "") in ("", "pozivach", "zaiavnyk", "skarzhnyk", "stiahuvach"):
            for key in ["full_name", "birth_date", "address", "identifier", "phone", "email"]:
                context.setdefault(f"plaintiff_{key}", context.get(f"client_{key}", ""))
    if model_name == "case" and getattr(source_obj, "status", "") == "vidpovidach" and context.get("client_full_name"):
        for key in ["full_name", "birth_date", "address", "identifier", "phone", "email"]:
            context.setdefault(f"defendant_{key}", context.get(f"client_{key}", ""))
    context.setdefault("plaintiff_email", context.get("plaintiff_email") or "відсутня")
    context.setdefault("defendant_email", context.get("defendant_email") or "відсутня")
    context.setdefault("plaintiff_ecourt", context.get("plaintiff_ecourt") or "не має зареєстрованого Електронного кабінету в підсистемі Електронний суд ЄСІТС")
    context.setdefault("defendant_ecourt", context.get("defendant_ecourt") or "не має зареєстрованого Електронного кабінету в підсистемі Електронний суд ЄСІТС")


def enrich_data(data: Dict[str, Any], scenario: DocumentScenario, source_obj=None) -> Dict[str, Any]:
    context: Dict[str, Any] = {}
    context.update(bureau_context())
    context.update(today_context())
    if source_obj:
        context.update(document_builder_context(source_obj))
    _ensure_party_fallbacks(context, source_obj)
    context.update({k: v for k, v in (data or {}).items() if v not in (None, "")})

    def _ensure(key, value):
        if not str(context.get(key, "") or "").strip():
            context[key] = value

    today = timezone.localdate()
    _ensure("today", today.strftime("%d.%m.%Y"))
    _ensure("today_text", format_date_ua(today))
    _ensure("document_date_text", context.get("document_date") or context.get("request_date_text") or format_date_ua(today))
    _ensure("request_date_text", context.get("document_date_text") or format_date_ua(today))
    _ensure("lawyer_full_name", "Станько Юрій Петрович")
    _ensure("lawyer_display_name", "Станько Юрієм Петровичем")
    _ensure("lawyer_sign_name", "Юрій СТАНЬКО")
    _ensure("claim_price_text", "позов немайнового характеру, ціна позову відсутня")
    _ensure("court_address", _court_address_from_name(context.get("court_name", "")))
    _ensure("response_post_address", "80300, Львівська область, місто Жовква, площа Вічева, буд. 15, кв.2; Одержувач: Адвокатське бюро Юрія Станька")
    _ensure("response_email", "yurastanko@ukr.net або stankolawyer@gmail.com")
    _ensure("certificate_info", "Належним чином посвідчена копія свідоцтва про право на заняття адвокатською діяльністю № 000752 видана 05.10.2017 року Радою адвокатів Львівської області")
    _ensure("order_info", "Оригінал ордеру на надання правової допомоги")
    _ensure("representation_text", "здійснюються заходи з представництва та захисту прав, свобод та законних інтересів Клієнта")
    _ensure("clients_contracts_text", _contract_phrase(context))

    if not context.get("case_context_text") and source_obj and source_obj.__class__.__name__.lower() == "case":
        context["case_context_text"] = _case_context_text(context)

    if not context.get("outgoing_number") and scenario.document_type == "advocate_request":
        context["outgoing_number"] = generate_outgoing_number(source_obj, context)

    for key in [
        "children_list", "evidence_list", "attachments_list", "request_items", "recipient_emails", "clients_contracts_text",
    ]:
        context[f"{key}_items"] = split_lines(context.get(key, ""))

    context["document_type_label"] = scenario.get_document_type_display()
    context["document_subject"] = scenario.subject or context.get("document_subject", "")
    context["document_full_title"] = f"{scenario.get_document_type_display()} {scenario.subject}".strip()
    return context


def build_initial_data(scenario: DocumentScenario, source_obj=None) -> Dict[str, str]:
    base_context = enrich_data({}, scenario, source_obj)
    initial: Dict[str, str] = {}
    for field in scenario.field_schema or []:
        key = field.get("key")
        if not key:
            continue
        value = ""
        if field.get("default_from"):
            value = value_from_context(field.get("default_from"), base_context)
        if not value and "default" in field:
            value = str(field.get("default") or "")
        if not value and key in base_context:
            value = str(base_context.get(key) or "")
        initial[key] = value
    return initial


def collect_post_data(scenario: DocumentScenario, post_data) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for field in scenario.field_schema or []:
        key = field.get("key")
        if not key:
            continue
        if field.get("type") == "checkbox":
            data[key] = "Так" if post_data.get(key) else ""
        else:
            data[key] = str(post_data.get(key, "") or "").strip()
    return data


def render_preview_html(scenario: DocumentScenario, data: Dict[str, Any], source_obj=None) -> str:
    context = enrich_data(data, scenario, source_obj)
    template_text = scenario.preview_template or "<h1>{{ document_full_title }}</h1><pre>{{ data }}</pre>"
    return Template(template_text).render(Context(context))



def make_json_safe(value: Any) -> Any:
    """Convert SLS/Django objects in scenario context to JSON-safe primitives.

    DocumentBuild.input_data is a JSONField. Scenario context may contain
    Django model instances from older helper functions (for example `case`).
    This sanitizer preserves useful readable values and prevents generation
    from crashing with "Object of type Case is not JSON serializable".
    """
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (list, tuple, set)):
        return [make_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}
    # Django model instance or any complex object. Keep a stable readable label.
    try:
        pk = getattr(value, "pk", None)
        model = value.__class__.__name__
        text = str(value)
        if pk is not None:
            return {"model": model, "id": pk, "label": text}
        return text
    except Exception:
        return ""


def json_safe_context(context: Dict[str, Any]) -> Dict[str, Any]:
    return {str(k): make_json_safe(v) for k, v in (context or {}).items()}

# -----------------------------------------------------------------------------
# DOCX Enterprise Renderer
# -----------------------------------------------------------------------------

def _set_cell_width(cell, width_twips: int):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.first_child_found_in("w:tcW")
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width_twips))
    tc_w.set(qn("w:type"), "dxa")


def _set_cell_margins(cell, top=80, start=80, bottom=80, end=80):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in [("top", top), ("start", start), ("bottom", bottom), ("end", end)]:
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def _run_font(run, size=12, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def _twips(value_cm: float) -> int:
    return int(value_cm * 567)


def _set_table_borders(table, color="FFFFFF", size="0"):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = f"w:{edge}"
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def _shade_cell(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def _cell_text(cell, text: str, size=12, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    for idx, part in enumerate(str(text or "").split("\n")):
        if idx:
            paragraph.add_run().add_break()
        run = paragraph.add_run(part)
        _run_font(run, size=size, bold=bold)
    return paragraph


def setup_legal_document(doc: Document, add_watermark: bool = True, body_size: int = 14):
    section = doc.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.65)

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style.font.size = Pt(body_size)
    style.paragraph_format.line_spacing = 1.08
    style.paragraph_format.space_after = Pt(0)

    for style_name in ["List Number", "List Bullet"]:
        try:
            st = doc.styles[style_name]
            st.font.name = "Times New Roman"
            st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
            st.font.size = Pt(body_size)
            st.paragraph_format.space_after = Pt(0)
        except Exception:
            pass

    if add_watermark:
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer.paragraph_format.space_before = Pt(0)
        footer.paragraph_format.space_after = Pt(0)
        run = footer.add_run("SLS - Stanko Legal System · Адвокатське бюро Юрія Станька")
        _run_font(run, 8, italic=True)
        try:
            run.font.color.rgb = None
        except Exception:
            pass


def p(doc: Document, text: str = "", align=None, bold=False, size=14, first_line=True, before=0, after=0, italic=False):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.08
    if first_line:
        paragraph.paragraph_format.first_line_indent = Inches(0.35)
    paragraph.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    run = paragraph.add_run(text or "")
    _run_font(run, size=size, bold=bold, italic=italic)
    return paragraph


def h(doc: Document, text: str, level=1):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_before = Pt(8 if level == 1 else 6)
    paragraph.paragraph_format.space_after = Pt(3)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(text)
    _run_font(run, size=14 if level == 1 else 14, bold=True)
    return paragraph


def numbered_items(doc: Document, items: Iterable[str], size=14):
    for item in items:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.25)
        paragraph.paragraph_format.first_line_indent = Inches(-0.25)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.08
        run = paragraph.add_run(str(item or ""))
        _run_font(run, size)


def _numbered(doc: Document, items: Iterable[str], start=1, size=14):
    n = start
    for item in items:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Inches(0.0)
        paragraph.paragraph_format.left_indent = Inches(0.25)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.08
        run = paragraph.add_run(f"{n}. {str(item or '').strip()}")
        _run_font(run, size)
        n += 1


def _inline_list(items: Iterable[str]) -> str:
    clean = [str(x).strip().rstrip(".;") for x in items if str(x).strip()]
    if not clean:
        return ""
    if len(clean) == 1:
        return clean[0]
    return "; ".join(clean[:-1]) + "; " + clean[-1]


def party_block(c: Dict[str, Any], prefix: str) -> str:
    birth = c.get(f"{prefix}_birth_date", "")
    if birth and not str(birth).strip().endswith("року") and re.search(r"\d{4}", str(birth)):
        birth = str(birth).strip() + " року народження"
    lines = [
        c.get(f"{prefix}_full_name", ""),
        birth,
        "зареєстроване місце проживання:" if c.get(f"{prefix}_address") else "",
        c.get(f"{prefix}_address", ""),
        f"Реєстраційний номер облікової картки платника податків {c.get(f'{prefix}_identifier','')}" if c.get(f"{prefix}_identifier") else "Реєстраційний номер облікової картки платника податків не зазначено",
        f"Номер засобу зв’язку: {c.get(f'{prefix}_phone','')}" if c.get(f"{prefix}_phone") else "Номер засобу зв’язку: не зазначено",
        f"Адреса електронної пошти: {c.get(f'{prefix}_email') or 'відсутня'}",
        f"Електронний кабінет: {c.get(f'{prefix}_ecourt') or 'не має зареєстрованого Електронного кабінету в підсистемі Електронний суд ЄСІТС'}",
    ]
    return "\n".join([x for x in lines if x])


def header_table_for_claim(doc: Document, c: Dict[str, Any]):
    table = doc.add_table(rows=4, cols=2)
    table.autofit = False
    _set_table_borders(table, color="FFFFFF", size="0")
    widths = [2300, 5000]
    rows = [
        ("Найменування суду, до якого\nподається заява:", f"{c.get('court_name','')}\nщо знаходиться за адресою:\n{c.get('court_address','')}".strip()),
        ("Позивач:", party_block(c, "plaintiff")),
        ("Відповідач:", party_block(c, "defendant")),
        ("Ціна позову:", c.get("claim_price_text") or "позов немайнового характеру, ціна позову відсутня"),
    ]
    for row, (label, value) in zip(table.rows, rows):
        for i, text in enumerate([label, value]):
            cell = row.cells[i]
            _set_cell_width(cell, widths[i])
            _set_cell_margins(cell, top=50, bottom=70, start=50, end=50)
            _cell_text(cell, text, size=12, bold=(i == 0), align=WD_ALIGN_PARAGRAPH.LEFT)
    return table


def _claim_children_text(children: list[str]) -> str:
    if not children:
        return "Від даного шлюбу сторони неповнолітніх дітей не мають або відомості про дітей не зазначені."
    if len(children) == 1:
        return f"Від даного шлюбу сторони мають дитину: {children[0]}."
    return "Від даного шлюбу сторони мають дітей, зокрема: " + _inline_list(children) + "."


def _claim_evidence_defaults(c: Dict[str, Any]) -> list[str]:
    items = split_lines(c.get("evidence_list"))
    if items:
        return items
    defaults = []
    if c.get("plaintiff_full_name"):
        defaults.append("Копія паспорта громадянина України та документа про присвоєння реєстраційного номера облікової картки платника податків позивача")
    if c.get("defendant_full_name"):
        defaults.append("Копія паспорта громадянина України та документа про присвоєння реєстраційного номера облікової картки платника податків відповідача")
    defaults.append(c.get("marriage_certificate") or "Свідоцтво про шлюб")
    if c.get("court_fee_receipt"):
        defaults.append(c.get("court_fee_receipt"))
    return defaults


def render_claim_divorce_docx(c: Dict[str, Any], output_path: Path) -> Path:
    doc = Document()
    setup_legal_document(doc, add_watermark=True, body_size=14)
    header_table_for_claim(doc, c)

    h(doc, "ПОЗОВНА ЗАЯВА", 1)
    p(doc, "про розірвання шлюбу", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=14, first_line=False)

    p(doc, "Скорочення, що вживаються у даній позовній заяві:", first_line=False)
    p(doc, "ЦПК України – Цивільний процесуальний кодекс України від 18.03.2004 р. № 1618-IV", first_line=False)
    p(doc, "СК України – Сімейний кодекс України від 10.01.2002 р. № 2947-ІІІ", first_line=False)
    p(doc, "Закон № 3674-VI – Закон України «Про судовий збір» від 08.07.2011 р. № 3674-VI", first_line=False)

    h(doc, "1. Щодо підсудності", 2)
    p(doc, "Суди розглядають у порядку цивільного судочинства справи, що виникають з цивільних, земельних, трудових, сімейних, житлових та інших правовідносин, крім справ, розгляд яких здійснюється в порядку іншого судочинства (частина 1 статті 19 ЦПК України).")
    p(doc, "Усі справи, що підлягають вирішенню в порядку цивільного судочинства, розглядаються місцевими загальними судами як судами першої інстанції, крім справ, визначених частинами другою - четвертою цієї статті (частина 1 статті 23 ЦПК України).")
    p(doc, "Відповідно до частини 1 статті 27 ЦПК України позови до фізичної особи пред’являються в суд за зареєстрованим у встановленому законом порядку місцем її проживання або перебування, якщо інше не передбачено законом.")
    p(doc, "Предметом даного позову є розірвання шлюбу, отже даний позов виник з сімейних правовідносин.")
    if c.get("defendant_address"):
        p(doc, f"Зареєстроване у встановленому законом порядку місце проживання відповідача знаходиться за адресою: {c.get('defendant_address')}.")
    p(doc, "До набрання чинності законом України щодо зміни системи місцевих судів на території України у зв’язку з утворенням (ліквідацією) районів відповідні місцеві суди продовжують здійснювати свої повноваження у межах територіальної юрисдикції, визначеної до набрання чинності Постановою Верховної Ради України «Про утворення та ліквідацію районів» від 17 липня 2020 року № 807-IX, але не довше ніж один рік з дня припинення чи скасування воєнного стану на території України.")
    p(doc, f"З огляду на вищевказане, дана заява подається на розгляд до {c.get('court_name') or 'відповідного місцевого загального суду'}, оскільки належить до предметної, суб’єктної, інстанційної та територіальної юрисдикції вказаного місцевого загального суду.")

    h(doc, "2. Виклад обставин, якими позивач обґрунтовує свої вимоги", 2)
    marriage_sentence = f"{c.get('marriage_date_text','')} позивач з відповідачем зареєстрували шлюб"
    if c.get("marriage_place"):
        marriage_sentence += f" у {c.get('marriage_place')}"
    if c.get("marriage_record_number"):
        marriage_sentence += f", про що зроблено актовий запис № {c.get('marriage_record_number')}"
    cert = c.get("marriage_certificate") or "свідоцтвом про шлюб"
    marriage_sentence += f", що стверджується {cert}."
    p(doc, marriage_sentence)
    p(doc, _claim_children_text(c.get("children_list_items") or []))

    circumstances = split_lines(c.get("circumstances_text")) or [
        "Підставою для розірвання шлюбу є ті обставини, що у сторін відсутні спільні інтереси, наявні різні погляди на життя, відсутнє взаєморозуміння. Сторони втратили почуття любові та поваги один до одного. З відповідачем спільного господарства не ведуть. Подальше спільне життя і збереження шлюбу неможливе."
    ]
    for line in circumstances:
        p(doc, line)
    p(doc, "Таким чином, сім’я фактично перестала існувати, а шлюб зареєстрований між сторонами має лише формальний характер.")
    p(doc, "Відповідно до частини 1 статті 24 СК України шлюб ґрунтується на вільній згоді жінки та чоловіка.")
    p(doc, "Шлюб припиняється внаслідок його розірвання (частина 2 статті 104 СК України).")
    p(doc, "Шлюб припиняється внаслідок його розірвання за позовом одного з подружжя на підставі рішення суду, відповідно до статті 110 цього Кодексу (частина 3 статті 105 СК України).")
    p(doc, "Відповідно до частини 2 статті 112 СК України суд постановляє рішення про розірвання шлюбу, якщо буде встановлено, що подальше спільне життя подружжя і збереження шлюбу суперечило б інтересам одного з них, інтересам їхніх дітей, що мають істотне значення.")
    p(doc, "Зважаючи на те, що сім’я перестала фактично існувати і шлюб має лише формальний характер, а подальше його збереження суперечить інтересам позивача, шлюб зареєстрований між сторонами має бути розірваний на підставі рішення суду.")
    p(doc, "У зв’язку із тим, що позивач не має наміру поновлювати шлюбні відносини з відповідачем, позивач вважає недоцільним надавати сторонам строк на примирення.")
    p(doc, "Відповідно до частини 1 статті 113 СК України особа, яка змінила своє прізвище у зв'язку з реєстрацією шлюбу, має право після розірвання шлюбу надалі іменуватися цим прізвищем або відновити своє дошлюбне прізвище.")
    if c.get("surname_after_divorce"):
        p(doc, f"Після розірвання шлюбу позивач має намір надалі іменуватись під прізвищем «{c.get('surname_after_divorce')}»" + (f", і не відновлювати своє дошлюбне прізвище «{c.get('maiden_surname')}»" if c.get("maiden_surname") else "") + ".")

    h(doc, "3. Зазначення доказів, що підтверджують обставини, якими позивач обґрунтовує свої вимоги", 2)
    evidence = _claim_evidence_defaults(c)
    p(doc, "На підтвердження обставин, на яких ґрунтується вимога, позивач зазначає про наявність у неї наступних письмових доказів:")
    _numbered(doc, evidence)

    h(doc, "4. Відомості щодо наявності у позивача або іншої особи оригіналів письмових або електронних доказів, копії яких додано до заяви", 2)
    p(doc, "Оригінали письмових доказів, копії яких додано до позовної заяви, знаходяться у розпорядженні позивача та можуть бути надані суду для огляду.")
    h(doc, "5. Відомості про вжиття заходів досудового врегулювання спору", 2)
    p(doc, "Заходи досудового врегулювання спору не здійснювались.")
    h(doc, "6. Відомості про вжиття заходів забезпечення доказів або позову до подання позовної заяви", 2)
    p(doc, "Заходи забезпечення доказів або позову до подання позовної заяви не здійснювались.")
    h(doc, "7. Попередній (орієнтовний) розрахунок суми судових витрат, які позивач поніс і які очікує понести в зв’язку із розглядом справи", 2)
    p(doc, "Судові витрати складаються з судового збору та витрат, пов’язаних з розглядом справи (частина 1 статті 133 ЦПК України).")
    p(doc, "Розмір судового збору, порядок його сплати, повернення і звільнення від сплати встановлюються законом (частина 2 статті 133 ЦПК України).")
    p(doc, "Відповідно до частини 1 статті 4 Закону України «Про судовий збір», судовий збір справляється у відповідному розмірі від прожиткового мінімуму для працездатних осіб, встановленого законом на 1 січня календарного року, в якому відповідна заява подається до суду.")
    fee = c.get("court_fee_amount") or "визначеному законом"
    receipt = c.get("court_fee_receipt")
    if receipt:
        p(doc, f"За подання до суду даної позовної заяви позивач сплатив судовий збір у розмірі {fee}, що підтверджується {receipt}.")
    else:
        p(doc, f"За подання до суду даної позовної заяви позивач повинен сплатити судовий збір у розмірі {fee}.")
    h(doc, "8. Щодо наявності інших судових спорів про той самий предмет з тих же підстав, та між тими сторонами", 2)
    p(doc, "На виконання пункту 10 частини 3 статті 175 ЦПК України позивач підтверджує, що ним не подано іншого позову до відповідача з тим самим предметом та з тих самих підстав.")
    p(doc, "Враховуючи вищевказане та керуючись статтями 104, 110, 112 Сімейного кодексу України від 10.01.2002 р. № 2947-ІІІ, статтями 4, 175 Цивільного процесуального кодексу України від 18.03.2004 р. № 1618-IV, -")
    h(doc, "ПРОШУ СУД:", 1)
    request = f"Розірвати шлюб між {c.get('plaintiff_full_name','')} та {c.get('defendant_full_name','')}, який зареєстрований {c.get('marriage_date_text','')}"
    if c.get("marriage_place"):
        request += f" у {c.get('marriage_place')}"
    if c.get("marriage_record_number"):
        request += f", про що зроблено актовий запис № {c.get('marriage_record_number')}"
    request += "."
    p(doc, request, first_line=False)

    h(doc, "Додатки:", 2)
    attachments = split_lines(c.get("attachments_list")) or evidence + ["Копія позовної заяви разом із додатками для відповідача"]
    _numbered(doc, attachments)
    p(doc, "З повагою", first_line=False, before=14)
    p(doc, f"{c.get('document_date_text') or c.get('today_text')}        __________________ позивач {c.get('plaintiff_full_name','')}", first_line=False)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    return output_path


def letterhead(doc: Document, c: Dict[str, Any]):
    p(doc, "ЮС", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=16, first_line=False)
    p(doc, c.get('bureau_name','АДВОКАТСЬКЕ БЮРО ЮРІЯ СТАНЬКА'), align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=12, first_line=False)
    p(doc, "LAW FIRM OF YURIY STANKO", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11, first_line=False)
    p(doc, f"{c.get('bureau_address')}; код за ЄДРПОУ {c.get('bureau_edrpou')}\nНомер засобу зв’язку: {c.get('bureau_phone')}\nАдреси електронної пошти: {c.get('bureau_email_1')}; {c.get('bureau_email_2')}", align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False, size=10)
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(8)
    p_pr = paragraph._p.get_or_add_pPr()
    border = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '8')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '000000')
    border.append(bottom)
    p_pr.append(border)


def _contract_phrase(context: Dict[str, Any]) -> str:
    client = context.get("client_full_name") or context.get("plaintiff_full_name") or "Клієнт"
    code = context.get("contract_number") or context.get("contract_code") or context.get("service_code") or ""
    date = context.get("contract_date_text") or context.get("contract_date") or ""
    if code and date:
        return f"договору № {code} від {date} про надання правової допомоги, укладеного з Клієнтом: {client}"
    if code:
        return f"договору № {code} про надання правової допомоги, укладеного з Клієнтом: {client}"
    return f"договору про надання правової допомоги, укладеного з Клієнтом: {client}"


def render_advocate_request_docx(c: Dict[str, Any], output_path: Path) -> Path:
    doc = Document()
    setup_legal_document(doc, add_watermark=False, body_size=12)
    letterhead(doc, c)
    p(doc, f"{c.get('request_date_text') or c.get('today_text')} Вих. № {c.get('outgoing_number','')}", first_line=False, before=8, size=12)
    p(doc, c.get("recipient_name", ""), first_line=False, size=12)
    if c.get("recipient_address"):
        p(doc, "адреса місцезнаходження:\n" + c.get("recipient_address", ""), first_line=False, size=12)
    if c.get("recipient_emails"):
        p(doc, "Адреса електронної пошти:\n" + c.get("recipient_emails", ""), first_line=False, size=12)
    h(doc, "АДВОКАТСЬКИЙ ЗАПИТ", 1)
    p(doc, "(в порядку статей 20, 24 Закону України «Про адвокатуру та адвокатську діяльність»)", align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False, size=12)
    contract_text = c.get("clients_contracts_text") or _contract_phrase(c)
    p(doc, f"На виконання {contract_text}, мною, адвокатом {c.get('lawyer_display_name','Станько Юрієм Петровичем')}, {c.get('representation_text') or 'здійснюються заходи з представництва та захисту прав, свобод та законних інтересів Клієнта'}.", size=12)
    if c.get("case_context_text"):
        p(doc, "Встановлено, що " + c.get("case_context_text", ""), size=12)
    if c.get("circumstances_text"):
        for line in split_lines(c.get("circumstances_text")) or [c.get("circumstances_text")]:
            p(doc, line, size=12)
    p(doc, "У зв’язку з необхідністю належного здійснення захисту прав та законних інтересів Клієнта, виникла необхідність в отриманні інформації та копій документів, що знаходяться у розпорядженні адресата адвокатського запиту.", size=12)
    p(doc, "З огляду на вищенаведене, керуючись статтями 20, 24 Закону України «Про адвокатуру та адвокатську діяльність» від 05.07.2012 року № 5076-VI, а саме правом під час здійснення адвокатської діяльності звертатися з адвокатськими запитами, у тому числі щодо отримання інформації та копій документів, до органів державної влади, органів місцевого самоврядування, їх посадових і службових осіб, підприємств, установ і організацій незалежно від форми власності та підпорядкування, громадських об’єднань, Прошу Вас:", size=12)
    _numbered(doc, c.get("request_items_items") or split_lines(c.get("request_items")) or ["Надати інформацію та копії документів, необхідні для надання правової допомоги."], size=12)
    p(doc, f"Запитувану інформацію та копії документів прошу надіслати рекомендованою кореспонденцією за адресою: {c.get('response_post_address') or '80300, Львівська область, місто Жовква, площа Вічева, буд. 15, кв.2; Одержувач: Адвокатське бюро Юрія Станька'}.", size=12)
    p(doc, f"Також, запитувану інформацію прошу надіслати за адресами електронної пошти: {c.get('response_email') or 'yurastanko@ukr.net або stankolawyer@gmail.com'}.", size=12)
    p(doc, "У відповідності до статті 24 Закону України «Про адвокатуру та адвокатську діяльність» від 05.07.2012 року № 5076-VI, інформацію та запитувані документи у даному адвокатському запиті прошу надати не пізніше 5 (п’яти) робочих днів з дня отримання запиту.", size=12)
    p(doc, "Поряд із цим, додатково повідомляю, відмова в наданні інформації на адвокатський запит, несвоєчасне або неповне надання інформації, надання інформації, що не відповідає дійсності, тягнуть за собою адміністративну відповідальність, передбачену статтею 212-3 КУпАП.", size=12)
    p(doc, "Вчинення в будь-якій формі перешкод до здійснення правомірної діяльності захисника чи представника особи по наданню правової допомоги або порушення встановлених законом гарантій їх діяльності та професійної таємниці є кримінальним правопорушенням, передбаченим статтею 397 Кримінального кодексу України.", size=12)
    h(doc, "ДОДАТКИ:", 2)
    _numbered(doc, [c.get("order_info") or "Оригінал ордеру на надання правової допомоги", c.get("certificate_info") or "Належним чином посвідчена копія свідоцтва про право на заняття адвокатською діяльністю № 000752 видана 05.10.2017 року Радою адвокатів Львівської області"], size=12)
    p(doc, "З повагою", first_line=False, before=14, size=12)
    p(doc, "Керуючий бюро - Адвокат        __________________        Юрій СТАНЬКО", first_line=False, size=12)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    return output_path


def html_to_plain_lines(html: str) -> Iterable[Tuple[str, str]]:
    text = html
    text = re.sub(r"<\s*h1[^>]*>(.*?)<\s*/\s*h1\s*>", lambda m: f"\n[[H1]]{m.group(1)}\n", text, flags=re.I | re.S)
    text = re.sub(r"<\s*h2[^>]*>(.*?)<\s*/\s*h2\s*>", lambda m: f"\n[[H2]]{m.group(1)}\n", text, flags=re.I | re.S)
    text = re.sub(r"<\s*h3[^>]*>(.*?)<\s*/\s*h3\s*>", lambda m: f"\n[[H2]]{m.group(1)}\n", text, flags=re.I | re.S)
    text = re.sub(r"<\s*li[^>]*>(.*?)<\s*/\s*li\s*>", lambda m: f"\n[[LI]]{m.group(1)}\n", text, flags=re.I | re.S)
    text = re.sub(r"<\s*p[^>]*>(.*?)<\s*/\s*p\s*>", lambda m: f"\n[[P]]{m.group(1)}\n", text, flags=re.I | re.S)
    text = re.sub(r"<\s*br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    for raw in text.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if not line:
            continue
        if line.startswith("[[H1]]"):
            yield "heading1", line[6:].strip()
        elif line.startswith("[[H2]]"):
            yield "heading2", line[6:].strip()
        elif line.startswith("[[LI]]"):
            yield "list_item", line[6:].strip()
        elif line.startswith("[[P]]"):
            yield "paragraph", line[5:].strip()
        else:
            yield "paragraph", line


def save_preview_as_docx(preview_html: str, output_path: Path, add_watermark=True) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    setup_legal_document(doc, add_watermark=add_watermark)
    for kind, line in html_to_plain_lines(preview_html):
        if kind == "heading1":
            h(doc, line, 1)
        elif kind == "heading2":
            h(doc, line, 2)
        elif kind == "list_item":
            numbered_items(doc, [line])
        else:
            p(doc, line)
    doc.save(str(output_path))
    return output_path


def scenario_output_folder(source_obj=None) -> Path:
    if source_obj:
        return document_builder_output_folder(source_obj)
    folder = Path(settings.SLS_ROOT) / "SLS Document Builder"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _select_template_for_scenario(scenario: DocumentScenario) -> Optional[DocumentTemplate]:
    tpl = getattr(scenario, "document_template", None)
    if tpl and getattr(tpl, "template_file", None):
        return tpl
    candidates = DocumentTemplate.objects.filter(is_active=True)
    code_match = candidates.filter(code=scenario.code).first()
    if code_match and code_match.template_file:
        return code_match
    return None


def render_scenario_docx(scenario: DocumentScenario, context: Dict[str, Any], preview_html: str, output_path: Path) -> Path:
    # Для двох базових сценаріїв використовуємо корпоративні renderer-и, щоб не втрачати форму,
    # шрифти, відступи, бланк адвокатського запиту і SLS-footer позову.
    if scenario.code == "claim-divorce":
        return render_claim_divorce_docx(context, output_path)
    if scenario.code == "advocate-request-universal":
        return render_advocate_request_docx(context, output_path)

    template = _select_template_for_scenario(scenario)
    if template and template.template_file:
        render_docx_template(template.template_file.path, output_path, context)
        return output_path
    return save_preview_as_docx(preview_html, output_path, add_watermark=getattr(scenario, "add_sls_footer", True))


def create_build(scenario: DocumentScenario, data: Dict[str, Any], source_obj=None, user=None, save_docx=False) -> DocumentBuild:
    context = enrich_data(data, scenario, source_obj)
    preview_html = render_preview_html(scenario, data, source_obj)
    title = render_string_template(scenario.output_title_template, context) or context.get("document_full_title") or scenario.name
    object_type = document_builder_object_type(source_obj) if source_obj else scenario.source_type
    object_label = document_builder_object_label(source_obj) if source_obj else "Без джерела"
    object_id = getattr(source_obj, "pk", None)

    output_path = ""
    if save_docx:
        filename = safe_document_filename(title)
        folder = scenario_output_folder(source_obj)
        path = folder / filename
        counter = 2
        while path.exists():
            path = folder / safe_document_filename(f"{title} ({counter})")
            counter += 1
        render_scenario_docx(scenario, context, preview_html, path)
        output_path = str(path)

    return DocumentBuild.objects.create(
        scenario=scenario,
        object_type=object_type,
        object_id=object_id,
        object_label=object_label,
        title=title,
        input_data=json_safe_context(context),
        preview_html=preview_html,
        output_path=output_path,
        created_by=user if getattr(user, "is_authenticated", False) else None,
    )
