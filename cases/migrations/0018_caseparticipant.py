# Generated for SLS Enterprise Sprint 5.3.1 — Cover Generator + Participants

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("cases", "0017_case_court_fee_amount_case_court_fee_note_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="CaseParticipant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("participant_type", models.CharField(choices=[("person", "Фізична особа"), ("company", "Юридична особа")], default="person", max_length=20, verbose_name="Тип учасника")),
                ("full_name", models.CharField(blank=True, max_length=300, verbose_name="ПІБ фізичної особи")),
                ("company_name", models.CharField(blank=True, max_length=300, verbose_name="Найменування юридичної особи")),
                ("birth_date", models.DateField(blank=True, null=True, verbose_name="Дата народження")),
                ("tax_number", models.CharField(blank=True, max_length=20, verbose_name="РНОКПП")),
                ("edrpou", models.CharField(blank=True, max_length=20, verbose_name="ЄДРПОУ")),
                ("address", models.CharField(blank=True, max_length=500, verbose_name="Адреса / місцезнаходження")),
                ("phone", models.CharField(blank=True, max_length=50, verbose_name="Телефон")),
                ("email", models.EmailField(blank=True, max_length=254, verbose_name="Електронна пошта")),
                ("procedural_status", models.CharField(choices=[("pozivach", "Позивач"), ("vidpovidach", "Відповідач"), ("tretya_osoba", "Третя особа"), ("tretya_osoba_no_claims", "Третя особа без самостійних вимог"), ("tretya_osoba_claims", "Третя особа із самостійними вимогами"), ("zaiavnyk", "Заявник"), ("zainteresovana_osoba", "Заінтересована особа"), ("borzhnyk", "Боржник"), ("stiahuvach", "Стягувач"), ("skarzhnyk", "Скаржник"), ("pidozriuvanyi", "Підозрюваний"), ("obvynuvachenyi", "Обвинувачений"), ("zasudzhenyi", "Засуджений"), ("poterpilyi", "Потерпілий"), ("svidok", "Свідок"), ("expert", "Експерт"), ("representative", "Представник"), ("admin_liability_person", "Особа, яка притягується до адміністративної відповідальності"), ("authority", "Орган / установа"), ("other", "Інший статус")], default="vidpovidach", max_length=60, verbose_name="Процесуальний статус")),
                ("custom_procedural_status", models.CharField(blank=True, max_length=120, verbose_name="Інший / уточнений процесуальний статус")),
                ("note", models.TextField(blank=True, verbose_name="Примітка")),
                ("sort_order", models.PositiveIntegerField(default=1, verbose_name="Порядок")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("case", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="participants", to="cases.case", verbose_name="Судова справа")),
            ],
            options={
                "verbose_name": "Учасник судової справи",
                "verbose_name_plural": "Учасники судової справи",
                "ordering": ["sort_order", "id"],
            },
        ),
        migrations.AddIndex(model_name="caseparticipant", index=models.Index(fields=["case", "sort_order"], name="cases_casep_case_id_3bd352_idx")),
        migrations.AddIndex(model_name="caseparticipant", index=models.Index(fields=["full_name"], name="cases_casep_full_na_6987b8_idx")),
        migrations.AddIndex(model_name="caseparticipant", index=models.Index(fields=["company_name"], name="cases_casep_company_9ca879_idx")),
        migrations.AddIndex(model_name="caseparticipant", index=models.Index(fields=["tax_number"], name="cases_casep_tax_num_af3b03_idx")),
        migrations.AddIndex(model_name="caseparticipant", index=models.Index(fields=["edrpou"], name="cases_casep_edrpou_d30596_idx")),
    ]
