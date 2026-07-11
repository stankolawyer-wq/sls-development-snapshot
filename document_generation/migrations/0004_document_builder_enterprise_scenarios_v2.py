# Generated manually for SLS Sprint 4.7 Document Builder Enterprise Scenario v2.

from django.db import migrations


CLAIM_FIELDS = [
    {"group":"source","group_label":"Джерело SLS", "key":"case_code", "label":"Код справи SLS", "type":"text", "default_from":"case_code", "width":"half"},
    {"group":"source","group_label":"Джерело SLS", "key":"contract_number", "label":"№ договору", "type":"text", "default_from":"contract_number", "width":"half"},
    {"group":"court","group_label":"Суд", "key":"court_name", "label":"Найменування суду", "type":"text", "default_from":"court_name", "required":True, "width":"half"},
    {"group":"court","group_label":"Суд", "key":"court_address", "label":"Адреса суду", "type":"textarea", "default_from":"court_address", "rows":2, "width":"half"},
    {"group":"plaintiff","group_label":"Позивач", "key":"plaintiff_full_name", "label":"ПІБ / найменування позивача", "type":"text", "default_from":"plaintiff_full_name", "required":True, "width":"half"},
    {"group":"plaintiff","group_label":"Позивач", "key":"plaintiff_birth_date", "label":"Дата народження", "type":"text", "default_from":"plaintiff_birth_date", "width":"half"},
    {"group":"plaintiff","group_label":"Позивач", "key":"plaintiff_address", "label":"Зареєстроване місце проживання / місцезнаходження", "type":"textarea", "default_from":"plaintiff_address", "rows":2, "width":"full"},
    {"group":"plaintiff","group_label":"Позивач", "key":"plaintiff_identifier", "label":"РНОКПП / ЄДРПОУ", "type":"text", "default_from":"plaintiff_identifier", "width":"half"},
    {"group":"plaintiff","group_label":"Позивач", "key":"plaintiff_phone", "label":"Телефон", "type":"text", "default_from":"plaintiff_phone", "width":"half"},
    {"group":"plaintiff","group_label":"Позивач", "key":"plaintiff_email", "label":"Email", "type":"text", "default_from":"plaintiff_email", "default":"відсутня", "width":"half"},
    {"group":"plaintiff","group_label":"Позивач", "key":"plaintiff_ecourt", "label":"Електронний кабінет", "type":"text", "default":"не має зареєстрованого Електронного кабінету в підсистемі Електронний суд ЄСІТС", "width":"half"},
    {"group":"defendant","group_label":"Відповідач", "key":"defendant_full_name", "label":"ПІБ / найменування відповідача", "type":"text", "default_from":"defendant_full_name", "required":True, "width":"half"},
    {"group":"defendant","group_label":"Відповідач", "key":"defendant_birth_date", "label":"Дата народження", "type":"text", "default_from":"defendant_birth_date", "width":"half"},
    {"group":"defendant","group_label":"Відповідач", "key":"defendant_address", "label":"Зареєстроване місце проживання / місцезнаходження", "type":"textarea", "default_from":"defendant_address", "rows":2, "width":"full"},
    {"group":"defendant","group_label":"Відповідач", "key":"defendant_identifier", "label":"РНОКПП / ЄДРПОУ", "type":"text", "default_from":"defendant_identifier", "width":"half"},
    {"group":"defendant","group_label":"Відповідач", "key":"defendant_phone", "label":"Телефон", "type":"text", "default_from":"defendant_phone", "width":"half"},
    {"group":"defendant","group_label":"Відповідач", "key":"defendant_email", "label":"Email", "type":"text", "default_from":"defendant_email", "default":"відсутня", "width":"half"},
    {"group":"defendant","group_label":"Відповідач", "key":"defendant_ecourt", "label":"Електронний кабінет", "type":"text", "default":"не має зареєстрованого Електронного кабінету в підсистемі Електронний суд ЄСІТС", "width":"half"},
    {"group":"marriage","group_label":"Шлюб", "key":"marriage_date_text", "label":"Дата реєстрації шлюбу", "type":"text", "required":True, "width":"third"},
    {"group":"marriage","group_label":"Шлюб", "key":"marriage_place", "label":"Місце реєстрації шлюбу", "type":"text", "required":True, "width":"third"},
    {"group":"marriage","group_label":"Шлюб", "key":"marriage_record_number", "label":"Актовий запис №", "type":"text", "width":"third"},
    {"group":"marriage","group_label":"Шлюб", "key":"marriage_certificate", "label":"Свідоцтво про шлюб: серія, номер, дата видачі, ким видано", "type":"textarea", "rows":3, "width":"full"},
    {"group":"children","group_label":"Діти", "key":"children_list", "label":"Діти / реквізити свідоцтв про народження (кожна дитина з нового рядка)", "type":"textarea", "rows":4, "width":"full"},
    {"group":"content","group_label":"Обставини та позиція", "key":"circumstances_text", "label":"Виклад обставин", "type":"textarea", "rows":6, "width":"full", "default":"Підставою для розірвання шлюбу є ті обставини, що у сторін відсутні спільні інтереси, наявні різні погляди на життя, відсутнє взаєморозуміння. Сторони втратили почуття любові та поваги один до одного, спільного господарства не ведуть. Подальше спільне життя і збереження шлюбу неможливе."},
    {"group":"content","group_label":"Обставини та позиція", "key":"surname_after_divorce", "label":"Прізвище після розірвання шлюбу", "type":"text", "width":"half"},
    {"group":"content","group_label":"Обставини та позиція", "key":"maiden_surname", "label":"Дошлюбне прізвище", "type":"text", "width":"half"},
    {"group":"costs","group_label":"Судовий збір", "key":"court_fee_amount", "label":"Розмір судового збору", "type":"text", "default":"1211,20 грн.", "width":"half"},
    {"group":"costs","group_label":"Судовий збір", "key":"court_fee_receipt", "label":"Квитанція / реквізити оплати", "type":"textarea", "rows":2, "width":"half"},
    {"group":"attachments","group_label":"Докази і додатки", "key":"evidence_list", "label":"Докази (кожний з нового рядка)", "type":"textarea", "rows":5, "width":"full"},
    {"group":"attachments","group_label":"Докази і додатки", "key":"attachments_list", "label":"Додатки (кожний з нового рядка)", "type":"textarea", "rows":6, "width":"full"},
    {"group":"finish","group_label":"Підпис", "key":"document_date_text", "label":"Дата документа", "type":"text", "default_from":"today_text", "width":"half"},
]

REQ_FIELDS = [
    {"group":"source","group_label":"Джерело SLS", "key":"client_full_name", "label":"Клієнт", "type":"text", "default_from":"client_full_name", "width":"half"},
    {"group":"source","group_label":"Джерело SLS", "key":"contract_number", "label":"№ договору / послуги", "type":"text", "default_from":"contract_number", "width":"half"},
    {"group":"header","group_label":"Дата і вихідний номер", "key":"request_date_text", "label":"Дата адвокатського запиту", "type":"text", "default_from":"today_text", "width":"half"},
    {"group":"header","group_label":"Дата і вихідний номер", "key":"outgoing_number", "label":"Вихідний номер", "type":"text", "default_from":"outgoing_number", "width":"half", "help":"SLS формує автоматично: перша буква прізвища клієнта / номер договору або послуги / порядковий номер."},
    {"group":"recipient","group_label":"Адресат", "key":"recipient_name", "label":"Кому адресується запит", "type":"textarea", "rows":2, "required":True, "width":"full"},
    {"group":"recipient","group_label":"Адресат", "key":"recipient_address", "label":"Адреса адресата", "type":"textarea", "rows":2, "width":"full"},
    {"group":"recipient","group_label":"Адресат", "key":"recipient_emails", "label":"Email адресата (кожний з нового рядка)", "type":"textarea", "rows":2, "width":"full"},
    {"group":"basis","group_label":"Підстава представництва", "key":"clients_contracts_text", "label":"Текст про договір / договори", "type":"textarea", "rows":3, "default_from":"clients_contracts_text", "width":"full"},
    {"group":"basis","group_label":"Підстава представництва", "key":"representation_text", "label":"Що здійснює адвокат", "type":"textarea", "rows":2, "default_from":"representation_text", "width":"full"},
    {"group":"basis","group_label":"Підстава представництва", "key":"case_context_text", "label":"Контекст справи / послуги", "type":"textarea", "rows":4, "default_from":"case_context_text", "width":"full"},
    {"group":"basis","group_label":"Підстава представництва", "key":"circumstances_text", "label":"Виклад обставин", "type":"textarea", "rows":5, "width":"full"},
    {"group":"request","group_label":"Що просимо надати", "key":"request_items", "label":"Перелік інформації / документів (кожний пункт з нового рядка)", "type":"textarea", "rows":7, "required":True, "width":"full"},
    {"group":"response","group_label":"Куди надіслати відповідь", "key":"response_post_address", "label":"Поштова адреса для відповіді", "type":"textarea", "rows":2, "default_from":"response_post_address", "width":"full"},
    {"group":"response","group_label":"Куди надіслати відповідь", "key":"response_email", "label":"Email для відповіді", "type":"text", "default_from":"response_email", "width":"full"},
    {"group":"attachments","group_label":"Додатки", "key":"order_info", "label":"Ордер", "type":"textarea", "rows":2, "default_from":"order_info", "width":"full"},
    {"group":"attachments","group_label":"Додатки", "key":"certificate_info", "label":"Свідоцтво адвоката", "type":"textarea", "rows":2, "default_from":"certificate_info", "width":"full"},
]


def upgrade(apps, schema_editor):
    DocumentScenario = apps.get_model("document_generation", "DocumentScenario")
    claim = DocumentScenario.objects.filter(code="claim-divorce").first()
    if claim:
        claim.field_schema = CLAIM_FIELDS
        claim.add_sls_footer = True
        claim.output_title_template = "Позовна заява про розірвання шлюбу {{ plaintiff_full_name }}"
        claim.save()
    req = DocumentScenario.objects.filter(code="advocate-request-universal").first()
    if req:
        req.field_schema = REQ_FIELDS
        req.add_sls_footer = False
        req.output_title_template = "Адвокатський запит {{ outgoing_number }}"
        req.save()


class Migration(migrations.Migration):
    dependencies = [("document_generation", "0003_scenario_template_footer_and_quality_defaults")]
    operations = [migrations.RunPython(upgrade, migrations.RunPython.noop)]
