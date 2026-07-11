from pathlib import Path

from django.conf import settings
from docx import Document
from docxtpl import DocxTemplate


MONTHS_UA = {
    1: "січня",
    2: "лютого",
    3: "березня",
    4: "квітня",
    5: "травня",
    6: "червня",
    7: "липня",
    8: "серпня",
    9: "вересня",
    10: "жовтня",
    11: "листопада",
    12: "грудня",
}


def format_date_ua(date_value):
    if not date_value:
        return ""
    return f"{date_value.day:02d} {MONTHS_UA[date_value.month]} {date_value.year} року"


def has_value(value):
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, bool):
        return value
    return True


def normalize_value(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value)


def add_line(doc, label, value):
    """Додає рядок тільки якщо значення фактично заповнене."""
    if not has_value(value):
        return False
    doc.add_paragraph(f"{label}: {normalize_value(value)}")
    return True


def add_section(doc, title, rows, level=2):
    """Додає розділ тільки якщо хоча б одне поле в ньому заповнене."""
    filtered = []
    for label, value in rows:
        if has_value(value):
            filtered.append((label, normalize_value(value)))
    if not filtered:
        return False
    doc.add_heading(title, level=level)
    for label, value in filtered:
        doc.add_paragraph(f"{label}: {value}")
    return True


def add_paragraph_if_value(doc, value):
    if has_value(value):
        doc.add_paragraph(normalize_value(value))
        return True
    return False


def add_items_section(doc, title, items, empty_text=None, level=2):
    items = [item for item in items if has_value(item)]
    if not items:
        if empty_text:
            doc.add_heading(title, level=level)
            doc.add_paragraph(empty_text)
        return False
    doc.add_heading(title, level=level)
    for item in items:
        doc.add_paragraph(normalize_value(item))
    return True


def yes_no(value):
    return "Так" if value else ""


def build_address(client):
    parts = []
    if client.registered_zip_code:
        parts.append(client.registered_zip_code)
    if client.registered_region:
        parts.append(client.registered_region)
    if client.registered_district:
        parts.append(client.registered_district)
    if client.registered_city:
        parts.append(client.registered_city)
    if client.registered_street:
        parts.append(f"вулиця {client.registered_street}")
    if client.registered_house:
        parts.append(f"будинок {client.registered_house}")
    if client.registered_apartment:
        parts.append(f"квартира {client.registered_apartment}")
    return ", ".join(parts)


def actual_address(client):
    if client.same_address:
        return build_address(client)
    parts = []
    for value in [
        client.actual_zip_code,
        client.actual_region,
        client.actual_district,
        client.actual_city,
        f"вулиця {client.actual_street}" if client.actual_street else "",
        f"будинок {client.actual_house}" if client.actual_house else "",
        f"квартира {client.actual_apartment}" if client.actual_apartment else "",
    ]:
        if value:
            parts.append(value)
    return ", ".join(parts)


def client_subject_name(client):
    if hasattr(client, "subject_name"):
        return client.subject_name()
    return f"{client.last_name} {client.first_name} {client.middle_name}".strip()


def client_representative_name(client):
    if getattr(client, "client_type", "person") == "company":
        name = f"{client.company_representative_last_name} {client.company_representative_first_name} {client.company_representative_middle_name}".strip()
        return name
    return f"{client.last_name} {client.first_name} {client.middle_name}".strip()


def client_identifier(client):
    if getattr(client, "client_type", "person") == "company":
        return client.company_edrpou or ""
    return client.tax_number or ""


def client_address(client):
    if getattr(client, "client_type", "person") == "company" and client.company_address:
        return client.company_address
    if getattr(client, "client_type", "person") == "fop" and client.fop_tax_address:
        return client.fop_tax_address
    return build_address(client)


def client_type_label(client):
    try:
        return client.get_client_type_display()
    except Exception:
        return "Фізична особа"


def contract_context(contract):
    client = contract.client
    client_full_name = client_subject_name(client)
    address = client_address(client)

    return {
        "contract_number": contract.contract_code(),
        "contract_date": format_date_ua(contract.contract_date),
        "contract_date_text": format_date_ua(contract.contract_date),
        "client_full_name": client_full_name,
        "client_full_name_upper": client_full_name.upper(),
        "client_name": client_full_name,
        "birth_date": format_date_ua(client.birth_date),
        "birth_date_text": format_date_ua(client.birth_date),
        "tax_number": client_identifier(client),
        "passport": client.passport or "",
        "address": address,
        "client_registered_address": address,
        "phone": client.phone or "",
        "amount": contract.total_amount() if hasattr(contract, "total_amount") else "",
        "client_initials": client_full_name,
        "client_type": client_type_label(client),
        "client_identifier": client_identifier(client),
        "client_representative": client_representative_name(client),
        "company_name": getattr(client, "company_name", "") or "",
        "company_edrpou": getattr(client, "company_edrpou", "") or "",
        "company_address": getattr(client, "company_address", "") or "",
        "fop_record_number": getattr(client, "fop_record_number", "") or "",
        "fop_kved": getattr(client, "fop_kved", "") or "",
        "case_number": "",
        "court_case_number": "",
        "subject": "",
        "court_name": "",
        "judge_name": "",
        "lawyer": "Юрій Станько",
        "bureau_name": "АДВОКАТСЬКЕ БЮРО ЮРІЯ СТАНЬКА",
        "bureau_address": "80300, Львівська область, місто Жовква, площа Вічева, 15/2",
        "bureau_edrpou": "41652831",
        "bureau_phone": "+38 093 64 65 607",
        "bureau_email_1": "yurastanko@ukr.net",
        "bureau_email_2": "stankolawyer@gmail.com",
        "lawyer_full_name": "Станько Юрій Петрович",
        "lawyer_short_name": "Ю.П. Станько",
        "client_short_name": (
            f"{client.first_name[:1]}.{client.middle_name[:1]}. {client.last_name}"
            if client.first_name and client.middle_name
            else client_full_name
        ),
    }


def generate_contract_docx(contract):
    template_path = settings.DOCUMENT_TEMPLATES_ROOT / "Договір_правова_допомога.docx"
    client = contract.client
    client_full_name = client_subject_name(client)

    if contract.folder_path:
        output_folder = Path(contract.folder_path)
    else:
        output_folder = Path(client.folder_path) / "Договір" / f"Договір {contract.contract_code().replace('/', '-')}"
        output_folder.mkdir(parents=True, exist_ok=True)

    safe_contract_code = contract.contract_code().replace("/", "-")
    file_name = f"Договір №{safe_contract_code}_{client_full_name}.docx"
    output_path = output_folder / file_name

    doc = DocxTemplate(template_path)
    doc.render(contract_context(contract))
    doc.save(output_path)
    return output_path


def generate_dossier_questionnaire(client):
    if not client.folder_path:
        raise ValueError("У досьє немає папки")

    output_folder = Path(client.folder_path) / "Анкета"
    output_folder.mkdir(parents=True, exist_ok=True)

    safe_code = client.dossier_number().replace("/", "-")
    client_full_name = client_subject_name(client)
    output_path = output_folder / f"Анкета досьє {safe_code}_{client_full_name}.docx"

    doc = Document()
    doc.add_heading(f"АНКЕТА ДОСЬЄ {client.dossier_number()}", level=1)

    add_section(doc, "Основні відомості", [
        ("Тип клієнта", client_type_label(client)),
        ("Клієнт / суб’єкт", client_full_name),
        ("Дата народження", format_date_ua(client.birth_date)),
        ("РНОКПП / ЄДРПОУ", client_identifier(client)),
        ("Паспорт", client.passport),
        ("Телефон", client.phone),
        ("Додатковий телефон", client.phone_extra),
        ("Email", client.email),
        ("Адреса / місцезнаходження", client_address(client)),
        ("Фактична адреса", actual_address(client)),
        ("IBAN", client.iban),
        ("Банк", client.bank_name),
        ("Джерело звернення", client.get_source_display() if client.source else ""),
    ])

    if client.client_type == "fop":
        add_section(doc, "Відомості про ФОП", [
            ("Дата державної реєстрації ФОП", format_date_ua(client.fop_registration_date)),
            ("Номер запису в ЄДР", client.fop_record_number),
            ("КВЕД / види діяльності", client.fop_kved),
            ("Податкова адреса", client.fop_tax_address),
        ])

    if client.client_type == "company":
        add_section(doc, "Відомості про юридичну особу", [
            ("Найменування", client.company_name),
            ("Код ЄДРПОУ", client.company_edrpou),
            ("Місцезнаходження", client.company_address),
            ("Керівник / представник", client_representative_name(client)),
            ("Посада / статус", client.company_representative_position),
            ("Підстава представництва", client.company_representative_basis),
        ])

    add_section(doc, "Додаткові відомості", [
        ("ВПО", yes_no(client.is_idp)),
        ("УБД", yes_no(client.is_ubd)),
        ("Пенсіонер", yes_no(client.is_pensioner)),
        ("Військовослужбовець", yes_no(client.is_military)),
        ("Особа з інвалідністю", yes_no(client.is_disabled)),
    ])

    add_section(doc, "Примітка", [("Примітка", client.note)])
    doc.save(output_path)
    return output_path


def generate_client_questionnaire(case):
    return generate_case_card(case)


def generate_intake_questionnaire(intake):
    if not intake.folder_path:
        raise ValueError("У звернення немає папки")

    output_folder = Path(intake.folder_path) / "Анкета"
    output_folder.mkdir(parents=True, exist_ok=True)

    safe_code = intake.code().replace("/", "-")
    person_name = intake.person_full_name() or "Без ПІБ"
    output_path = output_folder / f"Анкета {safe_code}_{person_name}.docx"

    doc = Document()
    doc.add_heading(f"АНКЕТА {intake.code()}", level=1)

    representative = f"{intake.company_representative_last_name} {intake.company_representative_first_name} {intake.company_representative_middle_name}".strip()

    add_section(doc, "Основні відомості", [
        ("Тип особи", intake.get_client_type_display()),
        ("Особа / суб’єкт", intake.person_full_name()),
        ("Телефон", intake.phone),
        ("Email", intake.email),
        ("Дата звернення", format_date_ua(intake.date)),
        ("Тип звернення", intake.intake_type_display_extended() if hasattr(intake, "intake_type_display_extended") else intake.get_intake_type_display()),
        ("Джерело звернення", intake.get_source_display() if intake.source else ""),
        ("Статус", intake.get_status_display() if intake.status else ""),
        ("Результат", intake.get_result_display() if intake.result else ""),
    ])

    if intake.client_type == "company":
        add_section(doc, "Юридична особа", [
            ("Код ЄДРПОУ", intake.company_edrpou),
            ("Місцезнаходження", intake.company_address),
            ("Керівник / представник", representative),
            ("Посада / статус", intake.company_representative_position),
            ("Підстава представництва", intake.company_representative_basis),
        ])

    if intake.client_type == "fop":
        add_section(doc, "Відомості про ФОП", [
            ("Номер запису ФОП у ЄДР", intake.fop_record_number),
            ("КВЕД / види діяльності", intake.fop_kved),
            ("Податкова адреса", intake.fop_tax_address),
        ])

    add_section(doc, "Суть звернення", [
        ("Коротка назва", intake.title),
        ("Опис", intake.description),
    ])

    add_section(doc, "Дата / час", [
        ("Дата виконання / консультації", format_date_ua(intake.deadline)),
        ("Час виконання / консультації", intake.deadline_time),
    ])

    add_section(doc, "Фінанси", [
        ("Вартість", intake.price),
        ("Оплачено", "Так" if intake.is_paid else ""),
    ])

    add_section(doc, "Примітки", [
        ("Примітка", intake.note),
        ("Примітка щодо результату", intake.result_note),
    ])

    doc.save(output_path)
    return output_path


def case_party_name(case):
    if case.client:
        return client_subject_name(case.client)
    if case.intake:
        return case.intake.person_full_name()
    return "Без клієнта"


def generate_case_card(case):
    if not case.folder_path:
        raise ValueError("У судової справи немає папки")

    output_folder = Path(case.folder_path) / "01_Картка справи"
    output_folder.mkdir(parents=True, exist_ok=True)

    safe_code = case.case_code().replace("/", "-")
    party_name = case_party_name(case)
    output_path = output_folder / f"Картка справи {safe_code}_{party_name}.docx"

    doc = Document()
    doc.add_heading(f"КАРТКА СПРАВИ {case.case_code()}", level=1)

    add_section(doc, "1. Тип справи та суб’єкт", [
        ("Тип судової справи", case.get_case_type_display()),
        ("Клієнт / особа", party_name),
    ])

    if case.client:
        add_section(doc, "2. Реквізити досьє", [
            ("Тип клієнта", client_type_label(case.client)),
            ("РНОКПП / ЄДРПОУ", client_identifier(case.client)),
            ("Керівник / представник", client_representative_name(case.client)),
            ("Номер досьє", case.client.dossier_number()),
            ("Телефон", case.client.phone),
            ("Email", case.client.email),
            ("Адреса / місцезнаходження", client_address(case.client)),
        ])
    elif case.intake:
        add_section(doc, "2. Разова послуга", [
            ("Разова послуга", case.intake.code()),
            ("Телефон", case.intake.phone),
            ("Email", case.intake.email),
            ("Дата звернення", format_date_ua(case.intake.date)),
            ("Назва послуги", case.intake.title),
            ("Вартість послуги", case.intake.price),
            ("Оплачено", "Так" if case.intake.is_paid else ""),
        ])

    if case.contract:
        add_section(doc, "3. Договір / підстава", [
            ("Договір", case.contract.contract_code()),
            ("Дата договору", format_date_ua(case.contract.contract_date)),
            ("Статус договору", case.contract.get_status_display()),
        ])
    elif case.case_type == "service":
        add_section(doc, "3. Договір / підстава", [
            ("Підстава", "Судова справа за разовою послугою без договору"),
        ])

    add_section(doc, "4. Основні відомості про справу", [
        ("Тип послуги", case.get_service_type_display()),
        ("Предмет справи", case.subject),
        ("Категорія справи", case.get_category_display()),
        ("Номер судової справи", case.court_case_number),
        ("Найменування суду", case.court_name),
        ("Склад суду / суддя", case.judge_name),
        ("Процесуальний статус", case.get_status_display()),
        ("Стадія справи", case.get_stage_display()),
        ("Результат", case.get_result_display() if getattr(case, "result", None) else ""),
    ])

    add_section(doc, "5. Характер позову", [
        ("Позов немайнового характеру", "Так" if case.is_non_property_claim else ""),
        ("Ціна позову", case.claim_amount_display() if case.claim_amount or case.is_non_property_claim else ""),
    ])

    add_section(doc, "6. Строки та процесуальні дати", [
        ("Дата відкриття провадження", format_date_ua(case.open_date)),
        ("Наступне судове засідання", format_date_ua(case.next_hearing)),
        ("Дата ухвалення рішення", format_date_ua(case.deadline)),
        ("Дата завершення справи", format_date_ua(case.date_closed)),
    ])

    add_section(doc, "7. Апеляційне провадження", [
        ("Найменування апеляційного суду", case.appeal_court_name),
        ("Головуючий суддя", case.appeal_judge_name),
        ("Дата подання апеляції", format_date_ua(case.appeal_filed_date)),
        ("Дата відкриття апеляційного провадження", format_date_ua(case.appeal_open_date)),
        ("Розглянуто", format_date_ua(case.appeal_review_date)),
        ("Результат", case.get_appeal_result_display() if getattr(case, "appeal_result", None) else ""),
    ])

    add_section(doc, "8. Касаційне провадження", [
        ("Найменування касаційного суду", case.cassation_court_name),
        ("Головуючий суддя", case.cassation_judge_name),
        ("Дата подання касаційної скарги", format_date_ua(case.cassation_filed_date)),
        ("Дата відкриття касаційного провадження", format_date_ua(case.cassation_open_date)),
        ("Розглянуто", format_date_ua(case.cassation_review_date)),
        ("Результат", case.get_cassation_result_display() if getattr(case, "cassation_result", None) else ""),
    ])

    add_section(doc, "9. Фінанси та виконавче провадження", [
        ("Нараховано за послуги бюро", case.total_contract_amount()),
        ("Сплачено за послуги бюро", case.total_paid()),
        ("Борг", case.debt()),
        ("Судовий збір / судові витрати", case.court_fee_display() if hasattr(case, "court_fee_display") else ""),
        ("Дата оплати судового збору", format_date_ua(getattr(case, "court_fee_payment_date", None))),
        ("Примітка щодо судового збору", getattr(case, "court_fee_note", "")),
        ("Виконавче провадження", case.get_enforcement_status_display() if case.enforcement_status != "no" else ""),
        ("Номер виконавчого провадження", case.enforcement_number),
        ("Статус справи", case.get_archive_status_display()),
        ("Примітка", case.note),
    ])

    hearing_items = []
    for hearing in case.hearings.all():
        parts = [
            format_date_ua(hearing.hearing_date),
            str(hearing.hearing_time) if hearing.hearing_time else "",
            hearing.court_name or case.court_name,
            hearing.judge_name or case.judge_name,
            f"зал: {hearing.courtroom}" if hearing.courtroom else "",
            f"результат: {hearing.get_result_display()}" if hearing.result else "",
            f"наступне: {format_date_ua(hearing.next_hearing)}" if hearing.next_hearing else "",
            f"примітка: {hearing.note}" if hearing.note else "",
        ]
        hearing_items.append(" | ".join([p for p in parts if has_value(p)]))
    add_items_section(doc, "10. Судові засідання", hearing_items)

    task_items = []
    for task in case.tasks.all():
        parts = [
            task.title,
            f"строк: {format_date_ua(task.deadline)}" if task.deadline else "",
            f"час: {task.deadline_time}" if task.deadline_time else "",
            f"пріоритет: {task.get_priority_display()}" if task.priority else "",
            f"статус: {task.get_status_display()}" if task.status else "",
            f"опис: {task.description}" if task.description else "",
        ]
        task_items.append(" | ".join([p for p in parts if has_value(p)]))
    add_items_section(doc, "11. Завдання", task_items)

    document_items = []
    for item in case.documents.all():
        parts = [
            item.get_document_type_display(),
            item.title,
            f"номер: {item.document_number}" if item.document_number else "",
            f"дата: {format_date_ua(item.document_date)}" if item.document_date else "",
            f"ким складений / від кого: {item.author}" if item.author else "",
            f"папка: {item.target_folder_name()}" if hasattr(item, "target_folder_name") else "",
            f"файл: {item.file.name}" if item.file else "",
            f"примітка: {item.note}" if item.note else "",
        ]
        document_items.append(" | ".join([p for p in parts if has_value(p)]))
    add_items_section(doc, "12. Документи", document_items)

    payment_items = []
    for payment in case.payments.all():
        parts = [
            format_date_ua(payment.payment_date),
            f"{payment.amount} грн" if payment.amount else "",
            payment.get_payment_type_display() if payment.payment_type else "",
            payment.get_status_display() if payment.status else "",
            payment.note,
        ]
        payment_items.append(" | ".join([p for p in parts if has_value(p)]))
    add_items_section(doc, "13. Платежі", payment_items)

    doc.save(output_path)
    return output_path


def money_ua(value):
    value = value or 0
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " грн"


def generate_contract_financial_history_docx(contract):
    """Експортує фінансову історію договору у DOCX.

    Джерело даних — Payment. Порожні дані не дублюються і не створюються.
    """
    if not contract.folder_path:
        raise ValueError("У договору немає папки")

    client_name = client_subject_name(contract.client)
    safe_contract_code = contract.contract_code().replace("/", "-")

    output_folder = Path(contract.folder_path) / "Фінансова історія"
    output_folder.mkdir(parents=True, exist_ok=True)
    output_path = output_folder / f"Фінансова історія договору {safe_contract_code}_{client_name}.docx"

    doc = Document()
    doc.add_heading("ФІНАНСОВА ІСТОРІЯ ДОГОВОРУ", level=1)

    add_section(doc, "Основні відомості", [
        ("Договір", contract.contract_code()),
        ("Дата договору", format_date_ua(contract.contract_date)),
        ("Клієнт / суб’єкт", client_name),
        ("Статус договору", contract.get_status_display() if contract.status else ""),
    ])

    add_section(doc, "Фінансовий підсумок", [
        ("Нараховано", money_ua(contract.total_amount())),
        ("Сплачено", money_ua(contract.total_paid())),
        ("Борг", "Оплачено" if contract.debt() == 0 else money_ua(contract.debt())),
        ("Судовий збір / судові витрати (не дохід бюро)", money_ua(contract.court_fee_total()) if contract.court_fee_total() else ""),
    ])

    payments = list(contract.financial_history_payments(include_court_fee=True))
    if payments:
        doc.add_heading("Фінансова історія", level=2)
        table = doc.add_table(rows=1, cols=5)
        table.style = "Table Grid"
        headers = ["Дата", "Документ", "Призначення", "Сума", "Статус"]
        for idx, header in enumerate(headers):
            table.rows[0].cells[idx].text = header

        for payment in payments:
            if payment.case_id and payment.case:
                document = f"Судова справа {payment.case.case_code()}"
            elif payment.intake_id and payment.intake:
                if payment.intake.intake_type == "consultation":
                    document = f"Консультація {payment.intake.code()}"
                elif payment.intake.intake_type == "single_service":
                    document = f"Разова послуга {payment.intake.code()}"
                else:
                    document = payment.intake.code()
            elif payment.client_id and payment.client:
                document = f"Досьє {payment.client.dossier_number()}"
            else:
                document = "—"

            row = table.add_row().cells
            row[0].text = format_date_ua(payment.payment_date)
            row[1].text = document
            row[2].text = payment.get_payment_type_display() if payment.payment_type else ""
            row[3].text = money_ua(payment.amount)
            row[4].text = "Оплачено" if payment.status == "paid" else "Не оплачено"
    else:
        doc.add_paragraph("Фінансових записів за цим договором ще немає.")

    doc.save(output_path)
    return output_path

# -----------------------------------------------------------------------------
# SLS Enterprise Sprint 5.3.1 — Cover Generator
# -----------------------------------------------------------------------------

def generate_case_cover(case, request=None):
    """Генерує обкладинку судової справи у форматі DOCX як один аркуш А4.

    Реалізація Cover Template Engine v2.1:
    - макет малюється на A4-полотні як високоякісне зображення;
    - DOCX містить одну повносторінкову обкладинку, тому верстка не «пливе»;
    - дані автоматично підтягуються із судової справи, договору, клієнта та учасників;
    - QR-код відсутній;
    - футер бюро оновлено.
    """
    if not case.folder_path:
        raise ValueError("У судової справи немає папки")

    from PIL import Image, ImageDraw, ImageFont
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.shared import Cm
    from pathlib import Path
    from django.utils import timezone
    import os

    # ------------------------------------------------------------------
    # Дані справи
    # ------------------------------------------------------------------
    def safe(value, default=""):
        if value is None:
            return default
        value = str(value).strip()
        return value if value else default

    def date(value):
        if not value:
            return ""
        try:
            return value.strftime("%d.%m.%Y")
        except Exception:
            return str(value)

    def time_value(value):
        if not value:
            return ""
        try:
            return value.strftime("%H:%M")
        except Exception:
            return str(value)

    def choice(obj, method_name, field_name=""):
        try:
            return getattr(obj, method_name)()
        except Exception:
            return safe(getattr(obj, field_name, ""))

    def get_client_name():
        if case.client:
            try:
                return client_subject_name(case.client)
            except Exception:
                return str(case.client)
        if case.intake:
            try:
                return case.intake.person_full_name()
            except Exception:
                return str(case.intake)
        return ""

    def get_dossier_code():
        if case.client:
            try:
                return case.client.dossier_number()
            except Exception:
                return ""
        return ""

    def get_contract_code():
        if case.contract:
            try:
                return case.contract.contract_code()
            except Exception:
                return str(case.contract)
        if case.intake:
            try:
                return case.intake.code()
            except Exception:
                return str(case.intake)
        return ""

    def get_contract_date():
        if case.contract:
            return date(getattr(case.contract, "contract_date", None))
        if case.intake:
            return date(getattr(case.intake, "date", None))
        return ""

    def get_case_status():
        try:
            return case.get_archive_status_display()
        except Exception:
            return safe(getattr(case, "archive_status", ""))

    def next_hearing_data():
        hearing = None
        try:
            hearing = case.hearings.filter(
                hearing_date__gte=timezone.localdate()
            ).order_by("hearing_date", "hearing_time").first()
        except Exception:
            hearing = None
        if hearing:
            return date(hearing.hearing_date), time_value(hearing.hearing_time)
        return date(getattr(case, "next_hearing", None)), ""

    category = choice(case, "get_category_display", "category")
    dossier = get_dossier_code()
    contract_no = get_contract_code()
    contract_dt = get_contract_date()
    case_code = safe(case.case_code())
    court_case_number = safe(case.court_case_number)
    court_name = safe(case.court_name)
    judge_name = safe(case.judge_name)
    subject = safe(case.subject)
    client_status = choice(case, "get_status_display", "status")
    client_full_name = get_client_name()
    open_date = date(getattr(case, "open_date", None))
    hearing_date, hearing_time = next_hearing_data()
    decision_date = date(getattr(case, "deadline", None))
    result = choice(case, "get_result_display", "result") if getattr(case, "result", None) else ""
    date_closed = date(getattr(case, "date_closed", None))
    archive_status = get_case_status()

    try:
        participants = list(case.participants.all()[:8])
    except Exception:
        participants = []

    participants_rows = []
    for participant in participants:
        try:
            name = participant.participant_name()
        except Exception:
            name = str(participant)
        try:
            status = participant.procedural_status_display()
        except Exception:
            status = ""
        participants_rows.append((name, status))

    # ------------------------------------------------------------------
    # A4 canvas
    # ------------------------------------------------------------------
    W, H = 1654, 2339  # A4 @ ~200 dpi
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)

    NAVY = (5, 25, 58)
    LINE = (46, 70, 105)
    GRID = (130, 145, 165)
    LIGHT = (244, 247, 251)
    BLACK = (8, 20, 38)
    WHITE = (255, 255, 255)

    def font_path(bold=False, serif=True):
        candidates = []
        if os.name == "nt":
            if serif:
                candidates += [
                    r"C:\Windows\Fonts\timesbd.ttf" if bold else r"C:\Windows\Fonts\times.ttf",
                    r"C:\Windows\Fonts\georgiab.ttf" if bold else r"C:\Windows\Fonts\georgia.ttf",
                ]
            else:
                candidates += [
                    r"C:\Windows\Fonts\seguisym.ttf",
                    r"C:\Windows\Fonts\segoeui.ttf",
                ]
            candidates += [
                r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
            ]
        candidates += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).exists():
                return candidate
        return None

    def font(size, bold=False, serif=True):
        path = font_path(bold=bold, serif=serif)
        if path:
            return ImageFont.truetype(path, size=size)
        return ImageFont.load_default()

    F_TITLE = font(57, True)
    F_SUBTITLE = font(35, True)
    F_LABEL = font(24, True)
    F_TEXT = font(30, False)
    F_TEXT_B = font(30, True)
    F_SMALL = font(19, False)
    F_SMALL_B = font(20, True)
    F_TINY = font(16, False)
    F_TINY_B = font(17, True)
    F_CASE = font(65, True)
    F_BOX = font(38, True)
    F_STAGE_DATE = font(38, True)
    F_FOOTER = font(20, True)

    def text_size(text, f):
        box = draw.textbbox((0, 0), str(text), font=f)
        return box[2] - box[0], box[3] - box[1]

    def center_text(text, box, f, fill=BLACK):
        x1, y1, x2, y2 = box
        tw, th = text_size(text, f)
        draw.text((x1 + (x2 - x1 - tw) / 2, y1 + (y2 - y1 - th) / 2 - 2), text, font=f, fill=fill)

    def wrap(text, f, max_width, max_lines=3):
        text = safe(text)
        if not text:
            return [""]
        words = text.split()
        lines, current = [], ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if text_size(candidate, f)[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        if len(lines) > max_lines:
            lines = lines[:max_lines]
            while lines[-1] and text_size(lines[-1] + "…", f)[0] > max_width:
                lines[-1] = lines[-1][:-1]
            lines[-1] += "…"
        return lines

    def draw_lines(text, x, y, max_width, f, fill=BLACK, line_gap=8, max_lines=3):
        lines = wrap(text, f, max_width, max_lines=max_lines)
        for line in lines:
            draw.text((x, y), line, font=f, fill=fill)
            y += f.size + line_gap
        return y

    def rect(x1, y1, x2, y2, outline=LINE, width=2, fill=None):
        draw.rectangle([x1, y1, x2, y2], outline=outline, width=width, fill=fill)

    def bar(x1, y1, x2, y2, text, size_font=F_SMALL_B):
        rect(x1, y1, x2, y2, outline=NAVY, width=2, fill=NAVY)
        center_text(text, (x1, y1, x2, y2), size_font, WHITE)

    def hline(x1, y, x2, color=LINE, width=2):
        draw.line([x1, y, x2, y], fill=color, width=width)

    def vline(x, y1, y2, color=LINE, width=2):
        draw.line([x, y1, x, y2], fill=color, width=width)

    # Outer border.
    rect(12, 12, W - 12, H - 12, NAVY, 2)

    # Header.
    center_text("АДВОКАТСЬКЕ БЮРО ЮРІЯ СТАНЬКА", (0, 35, W, 100), F_TITLE, NAVY)
    center_text("LAW FIRM OF YURIY STANKO", (0, 105, W, 158), F_SUBTITLE, NAVY)
    hline(60, 70, 245, NAVY, 5)
    hline(W - 245, 70, W - 60, NAVY, 5)
    hline(300, 135, 500, NAVY, 4)
    hline(W - 500, 135, W - 300, NAVY, 4)

    # Top boxes.
    y0 = 185
    x0 = 55
    box_h = 175
    w1, w2, w3, w4 = 360, 335, 360, 430
    gap = 22
    boxes = [
        (x0, y0, x0 + w1, y0 + box_h),
        (x0 + w1 + gap, y0, x0 + w1 + gap + w2, y0 + box_h),
        (x0 + w1 + gap + w2 + gap, y0, x0 + w1 + gap + w2 + gap + w3, y0 + box_h),
        (W - 55 - w4, y0, W - 55, y0 + box_h),
    ]
    labels = ["Тип судової справи:", "Досьє клієнта:", "Договір:"]
    values = [category, dossier, contract_no + (f"\nвід {contract_dt}" if contract_dt else "")]
    for b, label, value in zip(boxes[:3], labels, values):
        rect(*b, LINE, 2)
        center_text(label, (b[0], b[1] + 6, b[2], b[1] + 50), F_SMALL_B, NAVY)
        inner = (b[0] + 36, b[1] + 62, b[2] - 36, b[3] - 20)
        rect(*inner, GRID, 2)
        if "\n" in value:
            parts = value.split("\n", 1)
            center_text(parts[0], (inner[0], inner[1] + 8, inner[2], inner[1] + 58), F_BOX, NAVY)
            center_text(parts[1], (inner[0], inner[1] + 58, inner[2], inner[3]), F_LABEL, NAVY)
        else:
            center_text(value or "—", inner, F_BOX, NAVY)
    rect(*boxes[3], NAVY, 2, NAVY)
    center_text("СУДОВА СПРАВА", (boxes[3][0], boxes[3][1] + 10, boxes[3][2], boxes[3][1] + 65), F_SUBTITLE, WHITE)
    center_text(case_code or "—", (boxes[3][0], boxes[3][1] + 68, boxes[3][2], boxes[3][3] - 5), F_CASE, WHITE)

    # Main information.
    left_x = 60
    value_x = 410
    y = 405
    row_gap = 65
    rows = [
        ("Номер судової справи:", court_case_number, 1),
        ("Найменування суду:", court_name, 2),
        ("Склад суду / суддя:", judge_name, 1),
        ("Предмет справи:", subject, 3),
        ("Процесуальний статус\nКлієнта:", client_status, 1),
        ("Прізвище, ім’я, по батькові\nКлієнта:", client_full_name, 1),
        ("Дата договору:", contract_dt, 1),
    ]
    for label, value, max_lines in rows:
        draw_lines(label, left_x, y, 320, F_LABEL, NAVY, line_gap=4, max_lines=2)
        y_end = draw_lines(value or "________________", value_x, y, 430, F_TEXT, BLACK, line_gap=5, max_lines=max_lines)
        hline(value_x - 5, max(y + 42, y_end + 2), value_x + 430, LINE, 2)
        y += row_gap if max_lines <= 1 else row_gap + 32 * (max_lines - 1)

    # Participants table.
    px1, py1, px2, py2 = 875, 405, 1595, 875
    bar(px1, py1, px2, py1 + 45, "ІНШІ УЧАСНИКИ СПРАВИ", F_SMALL_B)
    rect(px1, py1 + 45, px2, py2, GRID, 2)
    col1, col2 = px1 + 78, px1 + 500
    vline(col1, py1 + 45, py2, GRID, 2)
    vline(col2, py1 + 45, py2, GRID, 2)
    header_y = py1 + 45
    row_h = (py2 - header_y) // 9
    for i in range(10):
        hline(px1, header_y + i * row_h, px2, GRID, 2)
    center_text("№", (px1, header_y, col1, header_y + row_h), F_SMALL_B, NAVY)
    center_text("Учасник справи (ПІБ / назва)", (col1, header_y, col2, header_y + row_h), F_SMALL_B, NAVY)
    center_text("Процесуальний статус", (col2, header_y, px2, header_y + row_h), F_SMALL_B, NAVY)
    for i in range(1, 9):
        yy = header_y + i * row_h
        center_text(str(i), (px1, yy, col1, yy + row_h), F_SMALL, NAVY)
        if i <= len(participants_rows):
            name, status = participants_rows[i - 1]
            draw_lines(name, col1 + 20, yy + 8, col2 - col1 - 35, F_SMALL, BLACK, line_gap=2, max_lines=2)
            draw_lines(status, col2 + 18, yy + 8, px2 - col2 - 30, F_SMALL, BLACK, line_gap=2, max_lines=2)

    # Stage and result.
    sy1 = 950
    bar(60, sy1, 685, sy1 + 50, "СТАДІЯ СПРАВИ", F_LABEL)
    rect(60, sy1 + 50, 685, sy1 + 350, GRID, 2)
    draw.ellipse([88, sy1 + 85, 150, sy1 + 147], outline=NAVY, width=5)
    center_text("R", (88, sy1 + 85, 150, sy1 + 147), F_LABEL, NAVY)
    vline(119, sy1 + 147, sy1 + 290, NAVY, 4)
    draw.ellipse([88, sy1 + 226, 150, sy1 + 288], outline=NAVY, width=5)
    center_text("K", (88, sy1 + 226, 150, sy1 + 288), F_LABEL, NAVY)
    draw.text((210, sy1 + 100), "Дата відкриття провадження:", font=F_LABEL, fill=NAVY)
    draw.text((210, sy1 + 155), open_date or "«__».__.20__", font=F_STAGE_DATE, fill=NAVY)
    hline(210, sy1 + 220, 575, (170, 180, 200), 2)
    draw.text((210, sy1 + 250), "Наступне судове засідання:", font=F_LABEL, fill=NAVY)
    draw.text((210, sy1 + 305), (hearing_date or "«__».__.20__") + (f"    {hearing_time}" if hearing_time else ""), font=F_STAGE_DATE, fill=NAVY)

    rx1, ry1, rx2, ry2 = 715, sy1, 1595, sy1 + 350
    rect(rx1, ry1, rx2, ry2, GRID, 2)
    draw.text((rx1 + 60, ry1 + 55), "Дата ухвалення рішення:", font=F_LABEL, fill=NAVY)
    hline(rx1 + 420, ry1 + 75, rx2 - 60, LINE, 2)
    if decision_date:
        draw.text((rx1 + 430, ry1 + 42), decision_date, font=F_TEXT, fill=BLACK)
    draw.text((rx1 + 60, ry1 + 135), "Результат:", font=F_LABEL, fill=NAVY)
    draw.text((rx1 + 60, ry1 + 180), result or "", font=F_TEXT_B, fill=NAVY)
    hline(rx1 + 220, ry1 + 155, rx2 - 60, LINE, 2)
    hline(rx1 + 60, ry1 + 240, rx2 - 60, LINE, 2)
    hline(rx1 + 60, ry1 + 290, rx2 - 60, LINE, 2)

    # Appeal/cassation blocks.
    def process_block(yb, title):
        x1, x2 = 60, 1595
        bar(x1, yb, x1 + 750, yb + 42, title, F_SMALL_B)
        rect(x1, yb, x2, yb + 125, GRID, 2)
        cols = [x1, x1 + 355, x1 + 760, x1 + 1210, x2]
        for c in cols[1:-1]:
            vline(c, yb + 42, yb + 125, GRID, 2)
        labels = ["Дата подання:", "Дата відкриття провадження:", "Дата ухвалення судового рішення:", "Результат:"]
        for i, lab in enumerate(labels):
            draw.text((cols[i] + 22, yb + 60), lab, font=F_TINY_B, fill=NAVY)
            if i < 3:
                draw.text((cols[i] + 22, yb + 95), "«____» ______ 20___ р.", font=F_TINY, fill=BLACK)
            else:
                hline(cols[i] + 25, yb + 88, cols[i + 1] - 35, LINE, 2)
                hline(cols[i] + 25, yb + 112, cols[i + 1] - 35, LINE, 2)
    process_block(1325, "АПЕЛЯЦІЯ, НАЙМЕНУВАННЯ АПЕЛЯЦІЙНОГО СУДУ:")
    process_block(1455, "КАСАЦІЯ, НАЙМЕНУВАННЯ КАСАЦІЙНОГО СУДУ:")

    # Closing/status row.
    cy = 1595
    rect(60, cy, 1595, cy + 70, GRID, 2)
    vline(815, cy, cy + 70, GRID, 2)
    draw.text((100, cy + 22), "Дата завершення справи:", font=F_LABEL, fill=NAVY)
    draw.text((405, cy + 22), date_closed or "«____» ______ 20___ р.", font=F_LABEL, fill=BLACK)
    draw.text((860, cy + 22), "Статус справи:", font=F_LABEL, fill=NAVY)
    draw.text((1110, cy + 22), archive_status or "Активна", font=F_LABEL, fill=BLACK)

    # Roadmap.
    my = 1705
    hline(60, my + 10, 475, NAVY, 4)
    hline(1185, my + 10, 1595, NAVY, 4)
    center_text("ДОРОЖНЯ КАРТА СУДОВОЇ СПРАВИ", (0, my - 10, W, my + 55), F_LABEL, NAVY)
    steps = [
        ("📄", "ВІДКРИТТЯ\nПРОВАДЖЕННЯ", open_date),
        ("⚖", "ПІДГОТОВЧЕ\nЗАСІДАННЯ", ""),
        ("⚖", "РОЗГЛЯД\nСПРАВИ", ""),
        ("📄", "РІШЕННЯ\nСУДУ", decision_date),
        ("🏛", "АПЕЛЯЦІЯ", ""),
        ("🏛", "КАСАЦІЯ", ""),
        ("▣", "ЗАВЕРШЕННЯ\nСПРАВИ", date_closed),
    ]
    x_positions = [120, 350, 580, 810, 1040, 1270, 1500]
    for i, (icon, label, d) in enumerate(steps):
        x = x_positions[i]
        draw.ellipse([x - 42, my + 68, x + 42, my + 152], outline=NAVY, width=3)
        center_text(icon, (x - 42, my + 68, x + 42, my + 152), font(32, True, serif=False), NAVY)
        if i < len(steps) - 1:
            draw.line([x + 62, my + 110, x_positions[i + 1] - 62, my + 110], fill=NAVY, width=3)
            draw.polygon([(x_positions[i + 1] - 68, my + 102), (x_positions[i + 1] - 55, my + 110), (x_positions[i + 1] - 68, my + 118)], fill=NAVY)
        for j, line in enumerate(label.split("\n")):
            center_text(line, (x - 85, my + 160 + j * 24, x + 85, my + 185 + j * 24), F_TINY_B, NAVY)
        center_text(d or "«__» ____ 20__ р.", (x - 95, my + 220, x + 95, my + 245), F_TINY, BLACK)

    # Notes and logo.
    ny = 2035
    rect(60, ny, 620, ny + 175, GRID, 2)
    draw.text((88, ny + 20), "ВАЖЛИВА ІНФОРМАЦІЯ ТА ПРИМІТКИ:", font=F_SMALL_B, fill=NAVY)
    for yy in [ny + 72, ny + 110, ny + 148]:
        hline(95, yy, 585, LINE, 2)
    center_text("⚖", (700, ny + 0, 955, ny + 120), font(82, True, serif=False), NAVY)
    center_text("LAW FIRM", (705, ny + 112, 950, ny + 155), F_SUBTITLE, NAVY)
    center_text("OF YURIY STANKO", (660, ny + 155, 990, ny + 205), F_LABEL, NAVY)

    # Footer.
    fy = 2255
    hline(60, fy - 18, 1595, NAVY, 4)
    draw.text((95, fy + 2), "●", font=font(36, True), fill=NAVY)
    draw.text((145, fy + 0), "80300, Львівська обл.,\nм. Жовква, площа Вічева, 15/2", font=F_FOOTER, fill=NAVY)
    draw.text((635, fy + 10), "☎", font=font(34, True, serif=False), fill=NAVY)
    draw.text((710, fy + 13), "+38 (093) 64 65 607", font=F_FOOTER, fill=NAVY)
    draw.text((1180, fy + 13), "✉", font=font(31, True, serif=False), fill=NAVY)
    draw.text((1240, fy + 13), "stankolawyer@gmail.com", font=F_FOOTER, fill=NAVY)

    # Save PNG next to generated DOCX for quick preview/printing if needed.
    output_folder = Path(case.folder_path) / "00_Обкладинка"
    output_folder.mkdir(parents=True, exist_ok=True)
    safe_code = safe(case.case_code(), "case").replace("/", "-")
    image_path = output_folder / f"Обкладинка судової справи {safe_code}.png"
    output_path = output_folder / f"Обкладинка судової справи {safe_code}.docx"
    img.save(image_path, quality=95)

    # DOCX with one full-page image: stable, printable, no layout drift.
    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(0)
    section.bottom_margin = Cm(0)
    section.left_margin = Cm(0)
    section.right_margin = Cm(0)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = 0
    p.paragraph_format.space_after = 0
    p.alignment = 1
    run = p.add_run()
    run.add_picture(str(image_path), width=Cm(21.0))
    doc.save(output_path)
    return output_path

# -----------------------------------------------------------------------------
# SLS Cover Engine — One-time service cover
# -----------------------------------------------------------------------------

def generate_intake_cover(intake, request=None):
    """Генерує корпоративну A4-обкладинку для разової послуги / консультації.

    Стиль узгоджено з обкладинкою судової справи: стабільна DOCX-сторінка
    створюється як повноформатне PNG-зображення, вставлене на аркуш А4.
    Це прибирає «плавання» таблиць Word і забезпечує однаковий друк.
    """
    if not intake.folder_path:
        raise ValueError("У звернення немає папки")

    from decimal import Decimal
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.shared import Cm
    from PIL import Image, ImageDraw, ImageFont

    NAVY = (6, 26, 56)
    NAVY2 = (8, 34, 78)
    WHITE = (255, 255, 255)
    BLACK = (17, 24, 39)
    LINE = (94, 111, 142)
    GRID = (135, 150, 174)
    LIGHT = (245, 248, 252)
    PAID = (15, 118, 110)
    DEBT = (185, 28, 28)

    W, H = 1654, 2339  # A4 at ~200 DPI

    def safe(value, default=""):
        if value is None:
            return default
        value = str(value).strip()
        return value if value else default

    def date(value):
        if not value:
            return ""
        try:
            return value.strftime("%d.%m.%Y")
        except Exception:
            return str(value)

    def time(value):
        if not value:
            return ""
        try:
            return value.strftime("%H:%M")
        except Exception:
            return str(value)

    def money(value):
        if value is None:
            return "0 грн"
        try:
            value = Decimal(value)
            if value == value.to_integral():
                return f"{int(value)} грн"
            return f"{value:.2f}".replace(".", ",") + " грн"
        except Exception:
            return f"{value} грн"

    def try_font(paths, size):
        for path in paths:
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
        return ImageFont.load_default()

    def font(size, bold=False, serif=True):
        if serif:
            paths = [
                "C:/Windows/Fonts/timesbd.ttf" if bold else "C:/Windows/Fonts/times.ttf",
                "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
            ]
        else:
            paths = [
                "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            ]
        return try_font(paths, size)

    F_TITLE = font(60, True)
    F_SUBTITLE = font(33, True)
    F_CASE = font(60, True)
    F_BOX = font(31, True)
    F_LABEL = font(24, True)
    F_TEXT = font(26)
    F_TEXT_B = font(27, True)
    F_SMALL = font(19)
    F_SMALL_B = font(19, True)
    F_TINY = font(16)
    F_TINY_B = font(16, True)
    F_FOOTER = font(20, True)
    F_ICON = font(34, True, serif=False)

    img = Image.new("RGB", (W, H), WHITE)
    draw = ImageDraw.Draw(img)

    def bbox(text, fnt):
        return draw.textbbox((0, 0), str(text), font=fnt)

    def center_text(text, box, fnt, fill=NAVY):
        text = safe(text)
        x1, y1, x2, y2 = box
        lines = text.split("\n") if text else [""]
        line_heights = []
        widths = []
        for line in lines:
            b = bbox(line, fnt)
            widths.append(b[2] - b[0])
            line_heights.append(b[3] - b[1])
        total_h = sum(line_heights) + max(0, len(lines) - 1) * 4
        y = y1 + ((y2 - y1) - total_h) / 2
        for i, line in enumerate(lines):
            x = x1 + ((x2 - x1) - widths[i]) / 2
            draw.text((x, y), line, font=fnt, fill=fill)
            y += line_heights[i] + 4

    def wrap_text(text, fnt, width):
        text = safe(text)
        if not text:
            return []
        lines = []
        for raw in text.split("\n"):
            words = raw.split()
            current = ""
            for word in words:
                candidate = f"{current} {word}".strip()
                b = bbox(candidate, fnt)
                if b[2] - b[0] <= width or not current:
                    current = candidate
                else:
                    lines.append(current)
                    current = word
            if current:
                lines.append(current)
        return lines

    def draw_lines(text, x, y, width, fnt, fill=BLACK, line_gap=5, max_lines=3):
        lines = wrap_text(text, fnt, width)[:max_lines]
        for i, line in enumerate(lines):
            draw.text((x, y + i * (fnt.size + line_gap)), line, font=fnt, fill=fill)
        return y + len(lines) * (fnt.size + line_gap)

    def rect(x1, y1, x2, y2, outline=LINE, width=2, fill=None):
        draw.rectangle([x1, y1, x2, y2], outline=outline, width=width, fill=fill)

    def hline(x1, y, x2, fill=NAVY, width=3):
        draw.line([x1, y, x2, y], fill=fill, width=width)

    def vline(x, y1, y2, fill=GRID, width=2):
        draw.line([x, y1, x, y2], fill=fill, width=width)

    def bar(x1, y1, x2, y2, text, fnt=F_LABEL):
        rect(x1, y1, x2, y2, NAVY, 2, NAVY)
        center_text(text, (x1, y1, x2, y2), fnt, WHITE)

    def intake_client_name():
        try:
            return intake.person_full_name()
        except Exception:
            return safe(intake)

    def dossier_code():
        if intake.client:
            try:
                return intake.client.dossier_number()
            except Exception:
                return ""
        return "—"

    def identifier():
        if intake.client:
            try:
                return client_identifier(intake.client)
            except Exception:
                return ""
        if intake.client_type == "company":
            return safe(getattr(intake, "company_edrpou", ""))
        return ""

    def address():
        if intake.client:
            try:
                return client_address(intake.client)
            except Exception:
                return ""
        if intake.client_type == "company":
            return safe(getattr(intake, "company_address", ""))
        if intake.client_type == "fop":
            return safe(getattr(intake, "fop_tax_address", ""))
        return ""

    def type_label():
        try:
            return intake.intake_type_display_extended()
        except Exception:
            try:
                return intake.get_intake_type_display()
            except Exception:
                return "Разова послуга"

    def status_label():
        try:
            return intake.get_status_display()
        except Exception:
            return safe(getattr(intake, "status", ""))

    def result_label():
        try:
            return intake.get_result_display()
        except Exception:
            return safe(getattr(intake, "result", ""))

    code = safe(intake.code())
    client = intake_client_name()
    price = getattr(intake, "price", None)
    paid_text = "Оплачено" if getattr(intake, "is_paid", False) else "Не оплачено"
    balance_text = "0 грн" if getattr(intake, "is_paid", False) else money(price)
    service_title = safe(getattr(intake, "title", ""))
    description = safe(getattr(intake, "description", ""))
    result_note = safe(getattr(intake, "result_note", ""))
    note = safe(getattr(intake, "note", ""))

    # Header.
    center_text("АДВОКАТСЬКЕ БЮРО ЮРІЯ СТАНЬКА", (0, 35, W, 95), F_TITLE, NAVY)
    center_text("LAW FIRM OF YURIY STANKO", (0, 95, W, 145), F_SUBTITLE, NAVY)
    hline(60, 68, 245, NAVY, 5)
    hline(W - 245, 68, W - 60, NAVY, 5)
    hline(300, 135, 500, NAVY, 4)
    hline(W - 500, 135, W - 300, NAVY, 4)

    # Top boxes.
    y0 = 185
    x0 = 55
    box_h = 175
    w1, w2, w3, w4 = 360, 335, 360, 430
    gap = 22
    boxes = [
        (x0, y0, x0 + w1, y0 + box_h),
        (x0 + w1 + gap, y0, x0 + w1 + gap + w2, y0 + box_h),
        (x0 + w1 + gap + w2 + gap, y0, x0 + w1 + gap + w2 + gap + w3, y0 + box_h),
        (W - 55 - w4, y0, W - 55, y0 + box_h),
    ]
    labels = ["Тип документа:", "Досьє клієнта:", "Дата звернення:"]
    values = ["Разова послуга", dossier_code(), date(intake.date)]
    for b, label, value in zip(boxes[:3], labels, values):
        rect(*b, LINE, 2)
        center_text(label, (b[0], b[1] + 6, b[2], b[1] + 50), F_SMALL_B, NAVY)
        inner = (b[0] + 36, b[1] + 62, b[2] - 36, b[3] - 20)
        rect(*inner, GRID, 2)
        center_text(value or "—", inner, F_BOX, NAVY)
    rect(*boxes[3], NAVY, 2, NAVY)
    center_text("РАЗОВА ПОСЛУГА", (boxes[3][0], boxes[3][1] + 10, boxes[3][2], boxes[3][1] + 65), F_SUBTITLE, WHITE)
    center_text(code or "—", (boxes[3][0], boxes[3][1] + 68, boxes[3][2], boxes[3][3] - 5), F_CASE, WHITE)

    # Client/service data + work table.
    left_x = 60
    value_x = 390
    y = 405
    row_gap = 62
    rows = [
        ("Клієнт:", client, 1),
        ("Тип особи:", safe(getattr(intake, "get_client_type_display", lambda: "")()), 1),
        ("РНОКПП / ЄДРПОУ:", identifier(), 1),
        ("Телефон:", getattr(intake, "phone", ""), 1),
        ("Email:", getattr(intake, "email", ""), 1),
        ("Адреса:", address(), 2),
        ("Коротка назва:", service_title, 2),
    ]
    for label, value, max_lines in rows:
        draw_lines(label, left_x, y, 300, F_LABEL, NAVY, line_gap=4, max_lines=2)
        y_end = draw_lines(value or "________________", value_x, y, 455, F_TEXT, BLACK, line_gap=5, max_lines=max_lines)
        hline(value_x - 5, max(y + 42, y_end + 2), value_x + 455, LINE, 2)
        y += row_gap if max_lines <= 1 else row_gap + 28 * (max_lines - 1)

    tx1, ty1, tx2, ty2 = 875, 405, 1595, 875
    bar(tx1, ty1, tx2, ty1 + 45, "КАРТА РАЗОВОЇ ПОСЛУГИ", F_SMALL_B)
    rect(tx1, ty1 + 45, tx2, ty2, GRID, 2)
    col = tx1 + 360
    vline(col, ty1 + 45, ty2, GRID, 2)
    row_h = (ty2 - (ty1 + 45)) // 7
    for i in range(8):
        hline(tx1, ty1 + 45 + i * row_h, tx2, GRID, 2)
    work_items = [
        "☐ Консультація",
        "☐ Аналіз документів",
        "☐ Адвокатський запит",
        "☐ Позов / заява",
        "☐ Скарга",
        "☐ Інший процесуальний документ",
        "☐ Направлення клієнту",
    ]
    for i, item in enumerate(work_items):
        yy = ty1 + 45 + i * row_h
        draw.text((tx1 + 25, yy + 15), item, font=F_SMALL_B, fill=NAVY)
        if i == 0:
            draw.text((col + 25, yy + 15), f"Статус: {status_label()}", font=F_SMALL_B, fill=BLACK)
        elif i == 1:
            draw.text((col + 25, yy + 15), f"Результат: {result_label()}", font=F_SMALL_B, fill=BLACK)
        elif i == 2:
            draw.text((col + 25, yy + 15), f"Строк: {date(intake.deadline) or '—'} {time(intake.deadline_time)}", font=F_SMALL_B, fill=BLACK)
        elif i == 3:
            draw.text((col + 25, yy + 15), "Виконавець: Юрій Станько", font=F_SMALL_B, fill=BLACK)

    # Description / result blocks.
    sy1 = 950
    bar(60, sy1, 685, sy1 + 50, "СУТЬ ЗВЕРНЕННЯ", F_LABEL)
    rect(60, sy1 + 50, 685, sy1 + 350, GRID, 2)
    draw_lines(description or "________________________________________________", 95, sy1 + 82, 540, F_TEXT, BLACK, line_gap=7, max_lines=7)
    for yy in [sy1 + 175, sy1 + 225, sy1 + 275, sy1 + 325]:
        hline(95, yy, 645, LINE, 2)

    rx1, ry1, rx2, ry2 = 715, sy1, 1595, sy1 + 350
    bar(rx1, ry1, rx2, ry1 + 50, "РЕЗУЛЬТАТ / ВИДАНИЙ ДОКУМЕНТ", F_LABEL)
    rect(rx1, ry1 + 50, rx2, ry2, GRID, 2)
    result_full = result_note or note or result_label()
    draw_lines(result_full or "________________________________________________", rx1 + 60, ry1 + 82, 760, F_TEXT, BLACK, line_gap=7, max_lines=7)
    for yy in [ry1 + 175, ry1 + 225, ry1 + 275, ry1 + 325]:
        hline(rx1 + 60, yy, rx2 - 60, LINE, 2)

    # Documents table.
    dy = 1325
    bar(60, dy, 1595, dy + 45, "ДОКУМЕНТИ ЗА РАЗОВОЮ ПОСЛУГОЮ", F_SMALL_B)
    rect(60, dy + 45, 1595, dy + 360, GRID, 2)
    cols = [60, 130, 820, 1110, 1595]
    for c in cols[1:-1]:
        vline(c, dy + 45, dy + 360, GRID, 2)
    row_h = 45
    for i in range(8):
        hline(60, dy + 45 + i * row_h, 1595, GRID, 2)
    headers = ["№", "Документ", "Тип", "Примітка"]
    for i, header in enumerate(headers):
        center_text(header, (cols[i], dy + 45, cols[i + 1], dy + 90), F_TINY_B, NAVY)
    docs = []
    try:
        docs = list(intake.documents.all()[:6])
    except Exception:
        docs = []
    for i in range(1, 7):
        yy = dy + 45 + i * row_h
        center_text(str(i), (cols[0], yy, cols[1], yy + row_h), F_TINY, NAVY)
        if i <= len(docs):
            doc_item = docs[i - 1]
            draw_lines(safe(getattr(doc_item, "title", "")), cols[1] + 16, yy + 8, cols[2] - cols[1] - 25, F_TINY, BLACK, max_lines=1)
            try:
                kind = doc_item.get_document_kind_display()
            except Exception:
                kind = safe(getattr(doc_item, "document_kind", ""))
            draw_lines(kind, cols[2] + 16, yy + 8, cols[3] - cols[2] - 25, F_TINY, BLACK, max_lines=1)
            draw_lines(safe(getattr(doc_item, "note", "")), cols[3] + 16, yy + 8, cols[4] - cols[3] - 25, F_TINY, BLACK, max_lines=1)

    # Financial block and control.
    fy = 1735
    bar(60, fy, 685, fy + 45, "ФІНАНСИ", F_LABEL)
    rect(60, fy + 45, 685, fy + 250, GRID, 2)
    fin_rows = [
        ("Вартість:", money(price)),
        ("Оплата:", paid_text),
        ("Залишок:", balance_text),
    ]
    for i, (lab, val) in enumerate(fin_rows):
        yy = fy + 75 + i * 55
        draw.text((95, yy), lab, font=F_LABEL, fill=NAVY)
        color = PAID if lab == "Оплата:" and intake.is_paid else (DEBT if lab == "Залишок:" and not intake.is_paid else BLACK)
        draw.text((285, yy), val, font=F_TEXT_B, fill=color)
        hline(285, yy + 38, 640, LINE, 2)

    bar(715, fy, 1595, fy + 45, "КОНТРОЛЬ ВИКОНАННЯ", F_LABEL)
    rect(715, fy + 45, 1595, fy + 250, GRID, 2)
    control_items = ["□ Прийнято документи", "□ Проведено аналіз", "□ Підготовлено документ", "□ Узгоджено з клієнтом", "□ Видано / направлено"]
    for i, item in enumerate(control_items):
        draw.text((760 + (i % 2) * 405, fy + 78 + (i // 2) * 56), item, font=F_SMALL_B, fill=NAVY)

    # Mini roadmap.
    my = 2020
    hline(60, my + 10, 475, NAVY, 4)
    hline(1185, my + 10, 1595, NAVY, 4)
    center_text("ДОРОЖНЯ КАРТА РАЗОВОЇ ПОСЛУГИ", (0, my - 10, W, my + 55), F_LABEL, NAVY)
    steps = [
        ("📥", "ЗВЕРНЕННЯ", date(intake.date)),
        ("📄", "ДОКУМЕНТИ", ""),
        ("🔎", "АНАЛІЗ", ""),
        ("✍", "ПІДГОТОВКА", date(intake.deadline)),
        ("✅", "РЕЗУЛЬТАТ", ""),
    ]
    x_positions = [180, 500, 820, 1140, 1460]
    for i, (icon, label, d) in enumerate(steps):
        x = x_positions[i]
        draw.ellipse([x - 42, my + 68, x + 42, my + 152], outline=NAVY, width=3)
        center_text(icon, (x - 42, my + 68, x + 42, my + 152), F_ICON, NAVY)
        if i < len(steps) - 1:
            draw.line([x + 62, my + 110, x_positions[i + 1] - 62, my + 110], fill=NAVY, width=3)
            draw.polygon([(x_positions[i + 1] - 68, my + 102), (x_positions[i + 1] - 55, my + 110), (x_positions[i + 1] - 68, my + 118)], fill=NAVY)
        center_text(label, (x - 110, my + 160, x + 110, my + 190), F_TINY_B, NAVY)
        center_text(d or "«__» ____ 20__ р.", (x - 115, my + 200, x + 115, my + 228), F_TINY, BLACK)

    # Notes + logo.
    ny = 2190
    rect(60, ny, 620, ny + 110, GRID, 2)
    draw.text((88, ny + 18), "ВАЖЛИВА ІНФОРМАЦІЯ ТА ПРИМІТКИ:", font=F_SMALL_B, fill=NAVY)
    hline(95, ny + 62, 585, LINE, 2)
    hline(95, ny + 92, 585, LINE, 2)
    center_text("⚖", (700, ny - 8, 955, ny + 70), font(64, True, serif=False), NAVY)
    center_text("LAW FIRM", (705, ny + 60, 950, ny + 95), F_SUBTITLE, NAVY)
    center_text("OF YURIY STANKO", (660, ny + 95, 990, ny + 132), F_LABEL, NAVY)

    # Footer.
    footer_y = 2290
    hline(60, footer_y - 18, 1595, NAVY, 4)
    draw.text((95, footer_y + 2), "●", font=font(32, True), fill=NAVY)
    draw.text((145, footer_y + 0), "80300, Львівська обл., м. Жовква, площа Вічева, 15/2", font=F_FOOTER, fill=NAVY)
    draw.text((815, footer_y + 0), "☎ +38 (093) 64 65 607", font=F_FOOTER, fill=NAVY)
    draw.text((1195, footer_y + 0), "✉ stankolawyer@gmail.com", font=F_FOOTER, fill=NAVY)

    output_folder = Path(intake.folder_path) / "00_Обкладинка"
    output_folder.mkdir(parents=True, exist_ok=True)
    safe_code = code.replace("/", "-") or "single-service"
    image_path = output_folder / f"Обкладинка разової послуги {safe_code}.png"
    output_path = output_folder / f"Обкладинка разової послуги {safe_code}.docx"
    img.save(image_path, quality=95)

    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(0)
    section.bottom_margin = Cm(0)
    section.left_margin = Cm(0)
    section.right_margin = Cm(0)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = 0
    p.paragraph_format.space_after = 0
    p.alignment = 1
    run = p.add_run()
    run.add_picture(str(image_path), width=Cm(21.0))
    doc.save(output_path)
    return output_path


# -----------------------------------------------------------------------------
# SLS Stage 4.1 — Universal Cover Engine integration
# Existing legacy functions above are intentionally kept for compatibility.
# These aliases route cover generation to the new Stage 4 Document Builder engine.
# -----------------------------------------------------------------------------
try:
    from document_builder.cover_engine import generate_case_cover as generate_case_cover
    from document_builder.cover_engine import generate_intake_cover as generate_intake_cover
except Exception:
    # If Pillow/docx dependencies are missing, Django can still import this module;
    # the actual error will be shown when the cover generation action is used.
    pass


# =============================================================================
# Sprint 4.2 — Document Builder Core
# =============================================================================

import re
from datetime import date

from django.template import Context, Template

from document_generation.models import DocumentTemplate, GeneratedDocument
from document_generation.smart_merge import collect_variables_from_docx, render_docx_template


SAFE_FILENAME_MAX_LENGTH = 140


def safe_document_filename(value, suffix=".docx"):
    value = normalize_value(value) or "Документ"
    value = re.sub(r'[<>:"/\\|?*]', "_", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value[:SAFE_FILENAME_MAX_LENGTH].strip(" ._")
    if not value:
        value = "Документ"
    if not value.lower().endswith(suffix.lower()):
        value = f"{value}{suffix}"
    return value


def render_string_template(template_string, context):
    if not has_value(template_string):
        return ""
    try:
        return Template(template_string).render(Context(context)).strip()
    except Exception:
        return normalize_value(template_string)


def today_context():
    today = date.today()
    return {
        "today": today.strftime("%d.%m.%Y"),
        "today_text": format_date_ua(today),
    }


def bureau_context():
    return {
        "bureau_name": "АДВОКАТСЬКЕ БЮРО ЮРІЯ СТАНЬКА",
        "bureau_short_name": "АБ Юрія Станька",
        "bureau_system_name": "SLS – Stanko Legal System",
        "bureau_address": "80300, Львівська область, місто Жовква, площа Вічева, 15/2",
        "bureau_edrpou": "41652831",
        "bureau_phone": "+38 (093) 64 65 607",
        "bureau_email": "stankolawyer@gmail.com",
        "bureau_email_1": "yurastanko@ukr.net",
        "bureau_email_2": "stankolawyer@gmail.com",
        "lawyer": "Юрій Станько",
        "lawyer_full_name": "Станько Юрій Петрович",
        "lawyer_short_name": "Ю.П. Станько",
    }


def client_context_for_builder(client, prefix="client"):
    if not client:
        return {}
    name = client_subject_name(client)
    identifier = client_identifier(client)
    address = client_address(client)
    return {
        f"{prefix}": client,
        f"{prefix}_id": client.pk,
        f"{prefix}_number": getattr(client, "client_number", "") or "",
        f"{prefix}_dossier_number": client.dossier_number() if hasattr(client, "dossier_number") else "",
        f"{prefix}_full_name": name,
        f"{prefix}_full_name_upper": name.upper(),
        f"{prefix}_name": name,
        f"{prefix}_short_name": (
            f"{client.first_name[:1]}.{client.middle_name[:1]}. {client.last_name}"
            if getattr(client, "first_name", "") and getattr(client, "middle_name", "")
            else name
        ),
        f"{prefix}_type": client_type_label(client),
        f"{prefix}_identifier": identifier,
        f"{prefix}_tax_number": getattr(client, "tax_number", "") or "",
        f"{prefix}_edrpou": getattr(client, "company_edrpou", "") or "",
        f"{prefix}_passport": getattr(client, "passport", "") or "",
        f"{prefix}_birth_date": format_date_ua(getattr(client, "birth_date", None)),
        f"{prefix}_address": address,
        f"{prefix}_registered_address": build_address(client),
        f"{prefix}_actual_address": actual_address(client),
        f"{prefix}_phone": getattr(client, "phone", "") or "",
        f"{prefix}_email": getattr(client, "email", "") or "",
        f"{prefix}_representative": client_representative_name(client),
        f"{prefix}_company_name": getattr(client, "company_name", "") or "",
        f"{prefix}_company_address": getattr(client, "company_address", "") or "",
    }


def contract_context_for_builder(contract):
    if not contract:
        return {}
    context = {
        "contract": contract,
        "contract_id": contract.pk,
        "contract_code": contract.contract_code() if hasattr(contract, "contract_code") else str(contract),
        "contract_number": contract.contract_code() if hasattr(contract, "contract_code") else str(contract),
        "contract_date": format_date_ua(getattr(contract, "contract_date", None)),
        "contract_date_text": format_date_ua(getattr(contract, "contract_date", None)),
        "contract_status": contract.get_status_display() if hasattr(contract, "get_status_display") else "",
        "contract_amount": contract.total_amount() if hasattr(contract, "total_amount") else "",
    }
    if getattr(contract, "client", None):
        context.update(client_context_for_builder(contract.client))
    return context



def participant_context_for_builder(participant, prefix):
    if not participant:
        return {}
    try:
        name = participant.participant_name()
    except Exception:
        name = str(participant)
    try:
        status = participant.procedural_status_display()
    except Exception:
        status = getattr(participant, "procedural_status", "") or ""
    return {
        f"{prefix}": participant,
        f"{prefix}_full_name": name,
        f"{prefix}_name": name,
        f"{prefix}_status": status,
        f"{prefix}_identifier": participant.participant_identifier() if hasattr(participant, "participant_identifier") else "",
        f"{prefix}_tax_number": getattr(participant, "tax_number", "") or "",
        f"{prefix}_edrpou": getattr(participant, "edrpou", "") or "",
        f"{prefix}_birth_date": format_date_ua(getattr(participant, "birth_date", None)),
        f"{prefix}_address": getattr(participant, "address", "") or "",
        f"{prefix}_phone": getattr(participant, "phone", "") or "",
        f"{prefix}_email": getattr(participant, "email", "") or "",
        f"{prefix}_type": participant.get_participant_type_display() if hasattr(participant, "get_participant_type_display") else "",
    }


def case_parties_context(case):
    """Формує змінні для сторін судової справи.

    Логіка:
    - клієнт підставляється у роль, яка зазначена в полі `status` судової справи;
    - інші сторони беруться з CaseParticipant за процесуальним статусом;
    - якщо окремого учасника немає, значення залишається порожнім.
    """
    context = {}
    role_prefix = {
        "pozivach": "plaintiff",
        "vidpovidach": "defendant",
        "tretya_osoba": "third_party",
        "tretya_osoba_no_claims": "third_party",
        "tretya_osoba_claims": "third_party",
        "zaiavnyk": "applicant",
        "zainteresovana_osoba": "interested_person",
        "borzhnyk": "debtor",
        "stiahuvach": "creditor",
        "skarzhnyk": "complainant",
        "admin_liability_person": "admin_liability_person",
    }

    client_role = getattr(case, "status", "") or ""
    client_prefix = role_prefix.get(client_role)
    if client_prefix and getattr(case, "client", None):
        client_ctx = client_context_for_builder(case.client, prefix=client_prefix)
        client_ctx[f"{client_prefix}_status"] = case.get_status_display() if hasattr(case, "get_status_display") else ""
        context.update(client_ctx)

    try:
        participants = list(case.participants.all())
    except Exception:
        participants = []

    grouped = {}
    for participant in participants:
        prefix = role_prefix.get(getattr(participant, "procedural_status", "") or "")
        if not prefix:
            continue
        grouped.setdefault(prefix, []).append(participant)
        if f"{prefix}_full_name" not in context:
            context.update(participant_context_for_builder(participant, prefix))

    for prefix, items in grouped.items():
        names = []
        for item in items:
            try:
                names.append(item.participant_name())
            except Exception:
                names.append(str(item))
        context[f"{prefix}_list"] = "\n".join([n for n in names if n])

    # Найчастіші аліаси для процесуальних документів.
    context.setdefault("plaintiff_full_name", "")
    context.setdefault("plaintiff_address", "")
    context.setdefault("plaintiff_identifier", "")
    context.setdefault("plaintiff_phone", "")
    context.setdefault("plaintiff_email", "")
    context.setdefault("defendant_full_name", "")
    context.setdefault("defendant_address", "")
    context.setdefault("defendant_identifier", "")
    context.setdefault("defendant_phone", "")
    context.setdefault("defendant_email", "")
    context.setdefault("third_party_full_name", "")
    context.setdefault("third_party_address", "")
    context.setdefault("third_party_identifier", "")
    return context

def case_context_for_builder(case):
    context = {
        "case": case,
        "case_id": case.pk,
        "case_code": case.case_code() if hasattr(case, "case_code") else str(case),
        "case_number": getattr(case, "case_number", "") or "",
        "case_sequence": getattr(case, "case_sequence", "") or "",
        "case_type": case.get_case_type_display() if hasattr(case, "get_case_type_display") else "",
        "case_service_type": case.get_service_type_display() if hasattr(case, "get_service_type_display") else "",
        "case_subject": getattr(case, "subject", "") or "",
        "subject": getattr(case, "subject", "") or "",
        "case_category": case.get_category_display() if hasattr(case, "get_category_display") else "",
        "court_case_number": getattr(case, "court_case_number", "") or "",
        "court_name": getattr(case, "court_name", "") or "",
        "judge_name": getattr(case, "judge_name", "") or "",
        "case_status": case.get_status_display() if hasattr(case, "get_status_display") else "",
        "case_stage": case.get_stage_display() if hasattr(case, "get_stage_display") else "",
        "case_result": case.get_result_display() if hasattr(case, "get_result_display") else "",
        "case_open_date": format_date_ua(getattr(case, "open_date", None)),
        "case_decision_date": format_date_ua(getattr(case, "deadline", None)),
        "case_closed_date": format_date_ua(getattr(case, "date_closed", None)),
        "appeal_court_name": getattr(case, "appeal_court_name", "") or "",
        "appeal_judge_name": getattr(case, "appeal_judge_name", "") or "",
        "appeal_filed_date": format_date_ua(getattr(case, "appeal_filed_date", None)),
        "appeal_open_date": format_date_ua(getattr(case, "appeal_open_date", None)),
        "appeal_review_date": format_date_ua(getattr(case, "appeal_review_date", None)),
        "appeal_result": case.get_appeal_result_display() if hasattr(case, "get_appeal_result_display") else "",
        "cassation_court_name": getattr(case, "cassation_court_name", "") or "",
        "cassation_judge_name": getattr(case, "cassation_judge_name", "") or "",
        "cassation_filed_date": format_date_ua(getattr(case, "cassation_filed_date", None)),
        "cassation_open_date": format_date_ua(getattr(case, "cassation_open_date", None)),
        "cassation_review_date": format_date_ua(getattr(case, "cassation_review_date", None)),
        "cassation_result": case.get_cassation_result_display() if hasattr(case, "get_cassation_result_display") else "",
        "lawyer": getattr(case, "lawyer", "") or "Юрій Станько",
    }
    if getattr(case, "client", None):
        context.update(client_context_for_builder(case.client))
    if getattr(case, "contract", None):
        context.update(contract_context_for_builder(case.contract))
    if getattr(case, "intake", None):
        context.update(intake_context_for_builder(case.intake))
    context.update(case_parties_context(case))
    return context


def intake_context_for_builder(intake):
    if not intake:
        return {}
    full_name = intake.person_full_name() if hasattr(intake, "person_full_name") else str(intake)
    return {
        "intake": intake,
        "intake_id": intake.pk,
        "intake_code": intake.code() if hasattr(intake, "code") else str(intake),
        "intake_title": getattr(intake, "title", "") or "",
        "intake_description": getattr(intake, "description", "") or "",
        "intake_person_full_name": full_name,
        "intake_phone": getattr(intake, "phone", "") or "",
        "intake_email": getattr(intake, "email", "") or "",
        "intake_date": format_date_ua(getattr(intake, "date", None)),
        "intake_deadline": format_date_ua(getattr(intake, "deadline", None)),
        "intake_status": intake.get_status_display() if hasattr(intake, "get_status_display") else "",
        "intake_result": intake.get_result_display() if hasattr(intake, "get_result_display") else "",
        "intake_price": getattr(intake, "price", "") or "",
    }


def legal_service_context_for_builder(service):
    context = {
        "service": service,
        "service_id": service.pk,
        "service_number": getattr(service, "service_number", "") or "",
        "service_code": f"П-{service.service_number:04d}" if getattr(service, "service_number", None) else "",
        "service_type": service.get_service_type_display() if hasattr(service, "get_service_type_display") else "",
        "service_title": getattr(service, "title", "") or "",
        "service_description": getattr(service, "description", "") or "",
        "service_deadline": format_date_ua(getattr(service, "deadline", None)),
        "service_price": getattr(service, "price", "") or "",
        "service_paid": "Так" if getattr(service, "is_paid", False) else "Ні",
        "service_status": service.get_status_display() if hasattr(service, "get_status_display") else "",
        "service_note": getattr(service, "note", "") or "",
    }
    if getattr(service, "client", None):
        context.update(client_context_for_builder(service.client))
    if getattr(service, "intake", None):
        context.update(intake_context_for_builder(service.intake))
    return context


def document_builder_context(obj):
    context = {}
    context.update(bureau_context())
    context.update(today_context())

    model_name = obj.__class__.__name__.lower()
    if model_name == "case":
        context.update(case_context_for_builder(obj))
    elif model_name == "legalservice":
        context.update(legal_service_context_for_builder(obj))
    elif model_name == "client":
        context.update(client_context_for_builder(obj))
    elif model_name == "contract":
        context.update(contract_context_for_builder(obj))
    elif model_name == "intake":
        context.update(intake_context_for_builder(obj))
    else:
        context["object"] = obj
        context["object_label"] = str(obj)
    return context


def document_builder_object_type(obj):
    model_name = obj.__class__.__name__.lower()
    if model_name == "case":
        return "case"
    if model_name == "legalservice":
        return "service"
    if model_name == "client":
        return "client"
    if model_name == "contract":
        return "contract"
    if model_name == "intake":
        return "intake"
    return "universal"


def document_builder_output_folder(obj):
    model_name = obj.__class__.__name__.lower()
    if getattr(obj, "folder_path", ""):
        base = Path(obj.folder_path)
        if model_name == "case":
            folder = base / "13_Згенеровані документи"
        elif model_name == "legalservice":
            folder = base / "Складений документ"
        else:
            folder = base / "Document Builder"
    else:
        folder = Path(settings.SLS_ROOT) / "Document Builder" / model_name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def document_builder_object_label(obj, context=None):
    context = context or document_builder_context(obj)
    object_type = document_builder_object_type(obj)
    if object_type == "case":
        return f"{context.get('case_code', '')} — {context.get('client_full_name', context.get('case_subject', ''))}".strip(" —")
    if object_type == "service":
        return f"{context.get('service_code', '')} — {context.get('client_full_name', context.get('service_title', ''))}".strip(" —")
    if object_type == "client":
        return context.get("client_full_name") or str(obj)
    if object_type == "contract":
        return context.get("contract_code") or str(obj)
    if object_type == "intake":
        return context.get("intake_code") or str(obj)
    return str(obj)


def generate_document_from_template(template, obj, user=None, output_folder=None):
    if isinstance(template, int):
        template = DocumentTemplate.objects.get(pk=template)

    object_type = document_builder_object_type(obj)
    if template.object_type not in (object_type, "universal"):
        raise ValueError(
            f"Шаблон '{template.name}' призначений для типу '{template.get_object_type_display()}', "
            f"а вибраний об'єкт має тип '{object_type}'."
        )

    if not template.template_file:
        raise ValueError("До шаблону не прикріплено DOCX-файл.")

    context = document_builder_context(obj)
    title = render_string_template(template.output_title_template, context) or template.name
    filename = safe_document_filename(title)
    output_folder = Path(output_folder) if output_folder else document_builder_output_folder(obj)
    output_path = output_folder / filename

    counter = 2
    while output_path.exists():
        output_path = output_folder / safe_document_filename(f"{title} ({counter})")
        counter += 1

    merge_result = render_docx_template(template.template_file.path, output_path, context)

    note_parts = [
        "Sprint 4.3 Smart Merge Engine",
        f"Замінено змінних: {merge_result.replaced_count}",
    ]
    if merge_result.found_variables:
        note_parts.append("Знайдені змінні: " + ", ".join(merge_result.found_variables))
    else:
        note_parts.append(
            "У шаблоні не знайдено змінних виду {{ variable }}. "
            "Документ збережено як копію шаблону без зміни тексту."
        )
    if merge_result.missing_variables:
        note_parts.append("Не заповнено змінні: " + ", ".join(merge_result.missing_variables))

    GeneratedDocument.objects.create(
        template=template,
        object_type=object_type,
        object_id=obj.pk,
        object_label=document_builder_object_label(obj, context),
        title=title,
        output_path=str(output_path),
        created_by=user if getattr(user, "is_authenticated", False) else None,
        note="\n".join(note_parts),
    )

    return output_path


def active_templates_for_object(obj):
    object_type = document_builder_object_type(obj)
    return DocumentTemplate.objects.filter(
        is_active=True,
        object_type__in=[object_type, "universal"],
    ).order_by("category", "name")
