from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Dict, Iterable, List

from django.conf import settings
from docx import Document
from docx.text.paragraph import Paragraph

TEMPLATE_DIR = Path(settings.BASE_DIR) / "document_scenarios" / "advocate_request"


def _safe(value) -> str:
    return "" if value is None else str(value).strip()


def _split_lines(value: str) -> List[str]:
    return [x.strip() for x in _safe(value).splitlines() if x.strip()]


def _replace_in_paragraph(paragraph: Paragraph, mapping: Dict[str, str]) -> None:
    """Replace markers while preserving the paragraph/run formatting as much as possible."""
    if not paragraph.runs:
        return
    full_text = paragraph.text
    if not any(marker in full_text for marker in mapping):
        return
    changed = False
    for run in paragraph.runs:
        text = run.text
        new_text = text
        for marker, value in mapping.items():
            new_text = new_text.replace(marker, value)
        if new_text != text:
            run.text = new_text
            changed = True
    if changed and not any(marker in paragraph.text for marker in mapping):
        return
    # Word may split a marker across runs. Fallback keeps paragraph style and first-run font.
    new_full = full_text
    for marker, value in mapping.items():
        new_full = new_full.replace(marker, value)
    paragraph.runs[0].text = new_full
    for run in paragraph.runs[1:]:
        run.text = ""


def _replace_in_table(table, mapping: Dict[str, str]) -> None:
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                _replace_in_paragraph(p, mapping)
            for nested in cell.tables:
                _replace_in_table(nested, mapping)


def _insert_paragraph_after(paragraph: Paragraph, text: str) -> Paragraph:
    new_p = deepcopy(paragraph._p)
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if not new_para.runs:
        new_para.add_run(text)
    else:
        new_para.runs[0].text = text
        for run in new_para.runs[1:]:
            run.text = ""
    return new_para


def _remove_paragraph(paragraph: Paragraph) -> None:
    p = paragraph._element
    parent = p.getparent()
    if parent is not None:
        parent.remove(p)


def _replace_block_marker(doc: Document, marker: str, paragraphs: Iterable[str]) -> None:
    """Replace a marker-only paragraph with one/many paragraphs, preserving template style."""
    for paragraph in list(doc.paragraphs):
        if marker in paragraph.text:
            texts = [x for x in paragraphs if _safe(x)]
            if not texts:
                _remove_paragraph(paragraph)
                return
            for text in reversed(texts):
                _insert_paragraph_after(paragraph, text)
            _remove_paragraph(paragraph)
            return
    # Also allow block markers inside table cells.
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in list(cell.paragraphs):
                    if marker in paragraph.text:
                        texts = [x for x in paragraphs if _safe(x)]
                        if not texts:
                            _remove_paragraph(paragraph)
                            return
                        for text in reversed(texts):
                            _insert_paragraph_after(paragraph, text)
                        _remove_paragraph(paragraph)
                        return


def _normalise_request_items(value: str) -> List[str]:
    rows = _split_lines(value)
    if not rows:
        return ["1. Надати запитувану інформацію та належним чином засвідчені копії документів."]
    out = []
    for idx, row in enumerate(rows, 1):
        stripped = row.strip()
        # keep user numbering if supplied; otherwise add SLS numbering
        if stripped[:2].replace('.', '').isdigit():
            out.append(stripped)
        elif stripped.startswith('-'):
            out.append(f"{idx}. {stripped.lstrip('-').strip()}")
        else:
            out.append(f"{idx}. {stripped}")
    return out


def _boolish(value) -> bool:
    return str(value).lower() in {"1", "true", "on", "yes", "так", "y"}


def _build_order_attachment(data: Dict[str, str]) -> str:
    number = _safe(data.get("order_number"))
    date = _safe(data.get("order_date")) or _safe(data.get("document_date_ua"))
    if number:
        return f"1. Оригінал ордеру на надання правової допомоги серії ВС № {number}, що виданий {date} Адвокатським бюро Юрія Станька;"
    return "1. Оригінал ордеру на надання правової допомоги;"


def _build_contract_copy_attachment(data: Dict[str, str]) -> str:
    if not _boolish(data.get("include_contract_copy")):
        return ""
    number = _safe(data.get("contract_number"))
    date = _safe(data.get("contract_date"))
    if number and date:
        return f"2. Копія договору № {number} від {date} про надання правової допомоги;"
    if number:
        return f"2. Копія договору № {number} про надання правової допомоги;"
    return "2. Копія договору про надання правової допомоги;"


def _certificate_attachment(data: Dict[str, str]) -> str:
    index = "3" if _boolish(data.get("include_contract_copy")) else "2"
    return f"{index}. Належним чином посвідчена копія свідоцтва про право на заняття адвокатською діяльністю № 000752 виданого 05.10.2017 року Радою адвокатів Львівської області."


def _build_intro(data: Dict[str, str]) -> str:
    client_name = _safe(data.get("client_full_name")) or "Клієнтом"
    contract_number = _safe(data.get("contract_number"))
    contract_date = _safe(data.get("contract_date"))
    if contract_number and contract_date:
        return (
            f"На виконання укладеного з {client_name} договору № {contract_number} від {contract_date} "
            f"про надання правової допомоги, мною, адвокатом Станько Юрієм Петровичем здійснюються "
            f"заходи з представництва та захисту прав, свобод та законних інтересів Клієнта."
        )
    if contract_number:
        return (
            f"На виконання укладеного з {client_name} договору № {contract_number} про надання правової допомоги, "
            f"мною, адвокатом Станько Юрієм Петровичем здійснюються заходи з представництва та захисту "
            f"прав, свобод та законних інтересів Клієнта."
        )
    return (
        f"На виконання укладеного з {client_name} договору про надання правової допомоги, мною, адвокатом "
        f"Станько Юрієм Петровичем здійснюються заходи з представництва та захисту прав, свобод та законних "
        f"інтересів Клієнта."
    )


def _build_delivery(data: Dict[str, str]) -> str:
    value = _safe(data.get("response_delivery"))
    if not value:
        return (
            "Запитувану інформацію та копії документів прошу надіслати рекомендованою кореспонденцією за адресою: "
            "80300, Львівська область, місто Жовква, площа Вічева, буд. 15, кв.2; Одержувач: Адвокатське бюро Юрія Станька."
        )
    if value.lower().startswith(("запитувану", "інформацію")):
        return value
    return "Запитувану інформацію та копії документів прошу надіслати рекомендованою кореспонденцією за адресою: " + value


def _build_mapping(data: Dict[str, str]) -> Dict[str, str]:
    recipient_address = _safe(data.get("recipient_address"))
    if recipient_address and not recipient_address.lower().startswith(("адреса", "місцезнаходження")):
        recipient_address = "Адреса : " + recipient_address
    recipient_email = _safe(data.get("recipient_email"))
    if recipient_email:
        recipient_email = "Адреса електронної пошти: " + recipient_email
    return {
        "{{request.header_line}}": f"{_safe(data.get('document_date_ua'))} Вих. № {_safe(data.get('outgoing_number'))}",
        "{{recipient.name}}": _safe(data.get("recipient_name")),
        "{{recipient.address}}": recipient_address,
        "{{recipient.email}}": recipient_email,
        "{{request.intro}}": _build_intro(data),
        "{{request.delivery_post}}": _build_delivery(data),
        "{{attachments.order}}": _build_order_attachment(data),
        "{{attachments.contract_copy}}": _build_contract_copy_attachment(data),
        "{{attachments.certificate}}": _certificate_attachment(data),
    }


def render_advocate_request_from_template(data: Dict[str, str], output_path: Path) -> None:
    """Render Advocate Request by filling an approved DOCX template only.

    The DOCX template is the source of truth for the letterhead, formatting,
    margins, typography, legal static text, attachments block and signature block.
    SLS only replaces markers and inserts user-supplied variable blocks.
    """
    template = TEMPLATE_DIR / "template.docx"
    if not template.exists():
        raise FileNotFoundError(f"Canonical advocate request template not found: {template}")
    doc = Document(template)

    mapping = _build_mapping(data)
    for paragraph in doc.paragraphs:
        _replace_in_paragraph(paragraph, mapping)
    for table in doc.tables:
        _replace_in_table(table, mapping)

    background = _split_lines(data.get("circumstances"))
    if not background:
        background = ["У зв’язку з необхідністю належного здійснення захисту прав та законних інтересів Клієнта виникла необхідність в отриманні інформації та копій документів."]
    _replace_block_marker(doc, "{{request.background}}", background)
    _replace_block_marker(doc, "{{request.items}}", _normalise_request_items(data.get("requested_information", "")))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)
