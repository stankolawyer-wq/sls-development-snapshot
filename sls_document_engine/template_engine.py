from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from copy import deepcopy
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.text.run import Run



class TemplateEngineError(Exception):
    pass


def safe(value) -> str:
    return "" if value is None else str(value).strip()


def boolish(value) -> bool:
    return str(value).lower() in {"1", "true", "on", "yes", "y", "так"}


_MARKER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}", re.MULTILINE)


def _marker_key(marker: str) -> str:
    match = _MARKER_RE.fullmatch(marker.strip())
    return match.group(1) if match else marker.strip().strip("{}").strip()


def _replace_markers(text: str, mapping: Dict[str, str]) -> tuple[str, bool]:
    """Replace markers regardless of spaces or Word line breaks inside braces."""
    if not text or "{{" not in text:
        return text, False
    values = {_marker_key(marker): safe(value) for marker, value in mapping.items()}

    def repl(match):
        key = match.group(1)
        return values.get(key, match.group(0))

    replaced = _MARKER_RE.sub(repl, text)
    return replaced, replaced != text


def find_unresolved_markers(doc: Document) -> List[str]:
    markers: set[str] = set()
    for paragraph in list(iter_all_paragraphs(doc)) + list(iter_header_footer_paragraphs(doc)):
        for match in _MARKER_RE.finditer(paragraph.text or ""):
            markers.add(match.group(1))
    return sorted(markers)


def _force_times_new_roman(run: Run) -> None:
    """Apply Times New Roman to dynamic text without touching size/bold/italic/underline.

    Word often stores Cyrillic font in w:eastAsia / w:cs, while python-docx
    only sets latin font through run.font.name. Setting all rFonts slots prevents
    generated Ukrainian text from randomly appearing in Calibri/Arial after
    marker replacement or LibreOffice conversion.
    """
    try:
        run.font.name = "Times New Roman"
        r_pr = run._element.get_or_add_rPr()
        r_fonts = r_pr.rFonts
        if r_fonts is None:
            r_fonts = r_pr._add_rFonts()
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            r_fonts.set(qn(attr), "Times New Roman")
    except Exception:
        # Rendering must never fail only because a run does not expose font XML.
        pass


def _style_run_like(target: Run, source: Run | None) -> None:
    """Copy the essential visual style from marker run to inserted run.

    We deliberately copy only text style attributes and font size, not paragraph
    spacing/alignment/list formatting. Those remain in the DOCX template.
    """
    if source is not None:
        try:
            target.bold = source.bold
            target.italic = source.italic
            target.underline = source.underline
            target.font.size = source.font.size
            target.font.color.rgb = source.font.color.rgb
            target.style = source.style
        except Exception:
            pass
    _force_times_new_roman(target)


def _find_marker_run(paragraph: Paragraph, marker: str | None = None) -> Run | None:
    if not paragraph.runs:
        return None
    if marker:
        for run in paragraph.runs:
            if marker in (run.text or ""):
                return run
    for run in paragraph.runs:
        if safe(run.text):
            return run
    return paragraph.runs[0]

def split_lines(value: str) -> List[str]:
    return [line.strip() for line in safe(value).splitlines() if line.strip()]


def normalise_numbered_list(value: str) -> List[str]:
    rows = split_lines(value)
    out = []
    for idx, row in enumerate(rows, 1):
        r = row.strip()
        if re.match(r"^\d+[\.)]\s+", r):
            out.append(r)
        elif r.startswith("-"):
            out.append(f"{idx}. {r.lstrip('-').strip()}")
        else:
            out.append(f"{idx}. {r}")
    return out


def _paragraph_contains(paragraph: Paragraph, marker: str) -> bool:
    key = re.escape(_marker_key(marker))
    return bool(re.search(r"\{\{\s*" + key + r"\s*\}\}", paragraph.text or "", re.MULTILINE))


def _clear_paragraph_keep_style(paragraph: Paragraph) -> None:
    if paragraph.runs:
        paragraph.runs[0].text = ""
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run("")


def _set_paragraph_text_keep_style(paragraph: Paragraph, text: str, marker: str | None = None) -> None:
    source_run = _find_marker_run(paragraph, marker)
    _clear_paragraph_keep_style(paragraph)
    if not paragraph.runs:
        run = paragraph.add_run(text)
    else:
        run = paragraph.runs[0]
        run.text = text
    _style_run_like(run, source_run)


def _insert_after(paragraph: Paragraph, text: str, marker: str | None = None) -> Paragraph:
    new_xml = deepcopy(paragraph._p)
    paragraph._p.addnext(new_xml)
    new_paragraph = Paragraph(new_xml, paragraph._parent)
    _set_paragraph_text_keep_style(new_paragraph, text, marker=marker)
    return new_paragraph


def _remove_paragraph(paragraph: Paragraph) -> None:
    element = paragraph._element
    parent = element.getparent()
    if parent is not None:
        parent.remove(element)


def replace_scalar_in_paragraph(paragraph: Paragraph, mapping: Dict[str, str]) -> None:
    full_text = paragraph.text or ""
    if not full_text or "{{" not in full_text:
        return

    # First preserve individual run formatting whenever a complete marker is in
    # one run. Marker syntax accepts {{key}}, {{ key }} and line-break spacing.
    touched = False
    for run in paragraph.runs:
        original = run.text or ""
        replaced, changed = _replace_markers(original, mapping)
        if changed:
            run.text = replaced
            _force_times_new_roman(run)
            touched = True

    # Word can split one marker across multiple runs. Rebuild only that
    # paragraph, retaining paragraph formatting and the marker run style.
    remaining = paragraph.text or ""
    replaced_full, changed_full = _replace_markers(remaining, mapping)
    if changed_full:
        first_marker = _MARKER_RE.search(remaining)
        marker = first_marker.group(0) if first_marker else None
        _set_paragraph_text_keep_style(paragraph, replaced_full, marker=marker)
    elif touched:
        for run in paragraph.runs:
            _force_times_new_roman(run)

def replace_scalar_in_table(table, mapping: Dict[str, str]) -> None:
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                replace_scalar_in_paragraph(paragraph, mapping)
            for nested in cell.tables:
                replace_scalar_in_table(nested, mapping)


def iter_all_paragraphs(doc: Document):
    for paragraph in doc.paragraphs:
        yield paragraph
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    yield paragraph
                for nested in cell.tables:
                    for nrow in nested.rows:
                        for ncell in nrow.cells:
                            for paragraph in ncell.paragraphs:
                                yield paragraph




def iter_header_footer_paragraphs(doc: Document):
    for section in doc.sections:
        for container in (section.header, section.footer, section.first_page_header, section.first_page_footer, section.even_page_header, section.even_page_footer):
            if container is None:
                continue
            for paragraph in container.paragraphs:
                yield paragraph
            for table in container.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            yield paragraph


def iter_all_tables(doc: Document):
    for table in doc.tables:
        yield table
    for section in doc.sections:
        for container in (section.header, section.footer, section.first_page_header, section.first_page_footer, section.even_page_header, section.even_page_footer):
            if container is None:
                continue
            for table in container.tables:
                yield table

def replace_block_marker(doc: Document, marker: str, lines: Iterable[str]) -> None:
    lines = [safe(line) for line in lines if safe(line)]
    for paragraph in list(iter_all_paragraphs(doc)):
        if _paragraph_contains(paragraph, marker):
            if not lines:
                _remove_paragraph(paragraph)
                return
            # Keep first item in original marker paragraph; add remaining items after it.
            _set_paragraph_text_keep_style(paragraph, lines[0], marker=marker)
            current = paragraph
            for line in lines[1:]:
                current = _insert_after(current, line, marker=marker)
            return


def build_advocate_request_values(data: Dict[str, str]) -> Tuple[Dict[str, str], Dict[str, List[str]]]:
    document_date_ua = safe(data.get("document_date_ua"))
    outgoing_number = safe(data.get("outgoing_number"))
    recipient_address = safe(data.get("recipient_address"))
    recipient_email = safe(data.get("recipient_email"))

    if recipient_address and not recipient_address.lower().startswith("адреса"):
        recipient_address = f"Адреса : {recipient_address}"
    email_line = f"Адреса електронної пошти : {recipient_email}" if recipient_email else ""

    client_name = safe(data.get("client_full_name")) or "Клієнтом"
    contract_number = safe(data.get("contract_number"))
    contract_date = safe(data.get("contract_date"))
    contract_date_phrase = contract_date if contract_date.endswith("року") else (contract_date + " року" if contract_date else "")
    if contract_number and contract_date:
        intro = (
            f"На виконання укладеного з {client_name} договору № {contract_number} від {contract_date_phrase} про надання правової допомоги, "
            f"мною, адвокатом Станько Юрієм Петровичем здійснюються заходи з представництва та захисту прав, свобод та законних інтересів Клієнта."
        )
    elif contract_number:
        intro = (
            f"На виконання укладеного з {client_name} договору № {contract_number} про надання правової допомоги, "
            f"мною, адвокатом Станько Юрієм Петровичем здійснюються заходи з представництва та захисту прав, свобод та законних інтересів Клієнта."
        )
    else:
        intro = (
            f"На виконання укладеного з {client_name} договору про надання правової допомоги, мною, адвокатом "
            f"Станько Юрієм Петровичем здійснюються заходи з представництва та захисту прав, свобод та законних інтересів Клієнта."
        )

    delivery_post = safe(data.get("delivery_post")) or "80300, Львівська область, місто Жовква, площа Вічева, буд. 15, кв.2; Одержувач: Адвокатське бюро Юрія Станька."
    if not delivery_post.lower().startswith(("інформацію", "запитувану")):
        delivery_post = "Інформацію та копії документів прошу надіслати рекомендованою кореспонденцією за адресою: " + delivery_post
    delivery_email = safe(data.get("delivery_email")) or "yurastanko@ukr.net або stankolawyer@gmail.com"
    if not delivery_email.lower().startswith("також"):
        delivery_email = "Також, запитувану інформацію прошу надіслати за адресами електронної пошти: " + delivery_email

    scalar = {
        "{{request.header_line}}": f"{document_date_ua} Вих. № {outgoing_number}",
        "{{recipient.name}}": safe(data.get("recipient_name")),
        "{{recipient.address}}": recipient_address,
        "{{recipient.email_line}}": email_line,
        "{{request.intro}}": intro,
        "{{request.delivery_post}}": delivery_post,
        "{{request.delivery_email}}": delivery_email,
    }

    facts = split_lines(data.get("request_facts"))
    if not facts:
        facts = ["У зв’язку із здійсненням представництва та захисту прав, свобод та законних інтересів Клієнта виникла необхідність в отриманні інформації та копій документів."]

    demands = normalise_numbered_list(data.get("request_demands"))
    if not demands:
        demands = ["1. Надати запитувану інформацію та належним чином засвідчені копії документів."]

    attachments: List[str] = []
    if boolish(data.get("include_order")):
        order_number = safe(data.get("order_number"))
        order_date = safe(data.get("order_date")) or document_date_ua
        if order_number:
            attachments.append(f"Оригінал ордеру на надання правової допомоги серії ВС № {order_number}, що виданий {order_date} Адвокатським бюро Юрія Станька;")
        else:
            attachments.append("Оригінал ордеру на надання правової допомоги;")
    if boolish(data.get("include_contract_copy")):
        if contract_number and contract_date:
            contract_date_phrase = contract_date if contract_date.endswith("року") else contract_date + " року"
            attachments.append(f"Копія договору № {contract_number} від {contract_date_phrase} про надання правової допомоги;")
        elif contract_number:
            attachments.append(f"Копія договору № {contract_number} про надання правової допомоги;")
        else:
            attachments.append("Копія договору про надання правової допомоги;")
    if boolish(data.get("include_certificate")):
        attachments.append("Належним чином посвідчена копія свідоцтва про право на заняття адвокатською діяльністю № 000752 виданого 05.10.2017 року Радою адвокатів Львівської області.")
    for line in split_lines(data.get("additional_attachments")):
        cleaned = re.sub(r"^\d+[\.)]\s*", "", line).strip()
        if cleaned:
            attachments.append(cleaned)
    numbered_attachments = [f"{i}. {line}" for i, line in enumerate(attachments, 1)]

    blocks = {
        "{{request.facts}}": facts,
        "{{request.demands}}": demands,
        "{{attachments.list}}": numbered_attachments,
    }
    return scalar, blocks


def _format_template(template: str, data: Dict[str, object]) -> str:
    from .scenario_engine import value_at

    def repl(match):
        return safe(value_at(data, match.group(1), ""))

    return re.sub(r"\{([A-Za-z0-9_.-]+)\}", repl, template or "")


def _compile_render_plan(scenario: dict, data: Dict[str, object]) -> Tuple[Dict[str, str], Dict[str, List[str]]]:
    from .scenario_engine import evaluate_condition, value_at

    render = scenario.get("render", {})
    values: Dict[str, object] = dict(data)

    for item in render.get("computed", []):
        key = item.get("key")
        if not key:
            continue
        if not evaluate_condition(item.get("when"), values):
            values[key] = ""
            continue
        values[key] = _format_template(str(item.get("template", item.get("text", ""))), values)

    scalar: Dict[str, str] = {}
    for marker, source in render.get("scalars", {}).items():
        scalar[str(marker)] = safe(value_at(values, str(source), ""))

    # Every declared field also gets a conventional {{field.key}} marker.
    from .scenario_engine import iter_fields
    for field in iter_fields(scenario):
        key = field["key"]
        marker = field.get("marker") or "{{" + key + "}}"
        value = value_at(values, key, "")
        if isinstance(value, list):
            value = "\n".join(safe(v) for v in value)
        scalar.setdefault(marker, safe(value))

    blocks: Dict[str, List[str]] = {}
    for block in render.get("blocks", []):
        marker = block.get("marker")
        if not marker or not evaluate_condition(block.get("when"), values):
            continue
        transform = block.get("transform", "lines")
        rows: List[str] = []
        if transform == "conditional_items":
            for item in block.get("items", []):
                if not evaluate_condition(item.get("when"), values):
                    continue
                if item.get("source"):
                    source_value = value_at(values, item["source"], "")
                    item_transform = item.get("transform", "lines")
                    if item_transform == "lines":
                        rows.extend(split_lines(source_value))
                    elif isinstance(source_value, list):
                        rows.extend(safe(v) for v in source_value if safe(v))
                else:
                    text = item.get("template") or item.get("text", "")
                    rendered = _format_template(str(text), values)
                    if rendered.strip():
                        rows.append(rendered)
        else:
            source_value = value_at(values, block.get("source", ""), "")
            if transform == "numbered_list":
                rows = normalise_numbered_list(source_value)
            elif transform == "lines":
                rows = split_lines(source_value)
            elif transform == "repeater":
                row_template = str(block.get("row_template", ""))
                for item in source_value or []:
                    if isinstance(item, dict):
                        rows.append(_format_template(row_template, {**values, **item}))
            else:
                rows = [safe(source_value)] if safe(source_value) else []
        if block.get("numbered"):
            rows = [f"{idx}. {re.sub(r'^\\d+[.)]\\s*', '', row).strip()}" for idx, row in enumerate(rows, 1)]
        blocks[str(marker)] = rows
    return scalar, blocks


def render_docx_template(template_path: Path, output_path: Path, data: Dict[str, object], scenario_code: str) -> None:
    """Backward-compatible facade over the Sprint 5.5C Enterprise pipeline."""
    from .enterprise_document_engine import EnterpriseRenderError, render_enterprise_docx
    try:
        render_enterprise_docx(Path(template_path), Path(output_path), data, scenario_code)
    except EnterpriseRenderError as exc:
        raise TemplateEngineError(str(exc)) from exc

def try_convert_docx_to_pdf(docx_path: Path) -> Optional[Path]:
    """Optional preview helper. If LibreOffice is installed, create PDF from the exact DOCX.
    The system still works without it; the DOCX remains the source of truth.
    """
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return None
    out_dir = Path(tempfile.mkdtemp(prefix="sls_doc_preview_"))
    try:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(docx_path)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        pdf = out_dir / (docx_path.stem + ".pdf")
        return pdf if pdf.exists() else None
    except Exception:
        return None
