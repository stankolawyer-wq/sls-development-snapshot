# Generated manually for SLS Document Builder Scenario Engine quality upgrade.

from django.db import migrations, models
import django.db.models.deletion


def upgrade_scenarios(apps, schema_editor):
    DocumentScenario = apps.get_model("document_generation", "DocumentScenario")
    claim = DocumentScenario.objects.filter(code="claim-divorce").first()
    if claim:
        claim.add_sls_footer = True
        claim.output_title_template = "Позовна заява про розірвання шлюбу {{ plaintiff_full_name }}"
        # Додаємо групи і ширини полів для табличної анкети; старі ключі зберігаються.
        schema = claim.field_schema or []
        group_map = {
            "court": ["court_name", "court_address"],
            "plaintiff": ["plaintiff_full_name", "plaintiff_birth_date", "plaintiff_address", "plaintiff_identifier", "plaintiff_phone", "plaintiff_email", "plaintiff_ecourt"],
            "defendant": ["defendant_full_name", "defendant_birth_date", "defendant_address", "defendant_identifier", "defendant_phone", "defendant_email", "defendant_ecourt"],
            "marriage": ["marriage_date_text", "marriage_place", "marriage_record_number", "marriage_certificate", "children_list"],
            "content": ["circumstances_text", "surname_after_divorce", "maiden_surname"],
            "costs": ["court_fee_amount", "court_fee_receipt"],
            "attachments": ["evidence_list", "attachments_list", "document_date_text"],
        }
        labels = {
            "court": "Суд",
            "plaintiff": "Позивач",
            "defendant": "Відповідач",
            "marriage": "Шлюб і діти",
            "content": "Обставини та вимоги",
            "costs": "Судові витрати",
            "attachments": "Докази і додатки",
        }
        for f in schema:
            for g, keys in group_map.items():
                if f.get("key") in keys:
                    f["group"] = g
                    f["group_label"] = labels[g]
            if f.get("type") == "textarea":
                f.setdefault("width", "full")
            else:
                f.setdefault("width", "half")
        claim.field_schema = schema
        claim.save()

    req = DocumentScenario.objects.filter(code="advocate-request-universal").first()
    if req:
        req.add_sls_footer = False
        req.output_title_template = "Адвокатський запит {{ outgoing_number }}"
        schema = req.field_schema or []
        group_map = {
            "header": ["request_date_text", "outgoing_number"],
            "recipient": ["recipient_name", "recipient_address", "recipient_emails"],
            "basis": ["clients_contracts_text", "representation_text", "case_context_text", "circumstances_text"],
            "request": ["request_items"],
            "response": ["response_post_address", "response_email"],
            "attachments": ["order_info", "certificate_info"],
        }
        labels = {
            "header": "Дата і вихідний номер",
            "recipient": "Адресат",
            "basis": "Підстава і обставини",
            "request": "Що просимо надати",
            "response": "Куди надіслати відповідь",
            "attachments": "Додатки",
        }
        for f in schema:
            for g, keys in group_map.items():
                if f.get("key") in keys:
                    f["group"] = g
                    f["group_label"] = labels[g]
            if f.get("key") == "outgoing_number":
                f["help"] = "SLS присвоює автоматично: перша буква прізвища клієнта / номер договору або послуги / порядковий номер. Можна змінити вручну."
            if f.get("type") == "textarea":
                f.setdefault("width", "full")
            else:
                f.setdefault("width", "half")
        req.field_schema = schema
        req.save()


class Migration(migrations.Migration):
    dependencies = [
        ("document_generation", "0002_sls_db_scenario_engine"),
    ]

    operations = [
        migrations.AddField(
            model_name="documentscenario",
            name="document_template",
            field=models.ForeignKey(blank=True, help_text="Якщо обрано, SLS генерує DOCX на основі цього шаблону і зберігає його форматування. Якщо порожньо — використовується корпоративний renderer сценарію.", null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="scenarios", to="document_generation.documenttemplate", verbose_name="DOCX-шаблон для збереження"),
        ),
        migrations.AddField(
            model_name="documentscenario",
            name="add_sls_footer",
            field=models.BooleanField(default=True, help_text="Для адвокатського запиту вимикається, бо там використовується власний фірмовий бланк.", verbose_name="Додавати нижній SLS-напис"),
        ),
        migrations.RunPython(upgrade_scenarios, migrations.RunPython.noop),
    ]
