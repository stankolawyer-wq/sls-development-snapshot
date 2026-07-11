from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from clients.models import Client
from contracts.models import Contract
from intakes.models import Intake
from services.numbering_service import NumberingService
from services.folder_service import FolderService


class Case(models.Model):
    CASE_TYPE_CHOICES = [
        ("contract", "Судова справа за договором"),
        ("service", "Судова справа за разовою послугою"),
    ]

    CATEGORY_CHOICES = [
        ("civil", "Цивільна"),
        ("administrative", "Адміністративна"),
        ("commercial", "Господарська"),
        ("criminal", "Кримінальна"),
        ("administrative_offense", "Справа про адмінправопорушення"),
    ]

    STATUS_CHOICES = [
        ("pozivach", "Позивач"),
        ("vidpovidach", "Відповідач"),
        ("tretya_osoba", "Третя особа"),
        ("zaiavnyk", "Заявник"),
        ("borzhnyk", "Боржник"),
        ("stiahuvach", "Стягувач"),
        ("skarzhnyk", "Скаржник"),
        ("pidozriuvanyi", "Підозрюваний"),
        ("obvynuvachenyi", "Обвинувачений"),
        ("zasudzhenyi", "Засуджений"),
        ("poterpilyi", "Потерпілий"),
        ("svidok", "Свідок"),
        ("admin_liability_person", "Особа, яка притягується до адміністративної відповідальності"),
    ]

    STAGE_CHOICES = [
        ("first_instance", "Перша інстанція"),
        ("appeal", "Апеляція"),
        ("cassation", "Касація"),
        ("execution", "Виконання рішення"),
    ]

    ARCHIVE_CHOICES = [
        ("active", "Активна"),
        ("suspended", "Зупинена"),
        ("completed", "Завершена"),
        ("archive", "Архів"),
    ]

    RESULT_CHOICES = [
        ("", "---------"),
        ("in_progress", "У провадженні"),
        ("satisfied", "Позов / заяву задоволено"),
        ("partially_satisfied", "Задоволено частково"),
        ("refused", "Відмовлено"),
        ("closed_proceeding", "Закрито провадження"),
        ("left_without_consideration", "Залишено без розгляду"),
        ("settlement", "Мирова угода"),
        ("court_order_issued", "Судовий наказ видано"),
        ("court_order_cancelled", "Судовий наказ скасовано"),
        ("criminal_acquittal", "Виправдано"),
        ("criminal_conviction", "Засуджено"),
        ("criminal_closed", "Кримінальне провадження закрито"),
        ("criminal_released", "Звільнено від кримінальної відповідальності"),
        ("criminal_agreement", "Угоду затверджено"),
        ("admin_penalty", "Накладено адміністративне стягнення"),
        ("admin_closed", "Провадження у справі про адмінправопорушення закрито"),
        ("admin_returned", "Матеріали повернуто на доопрацювання"),
        ("admin_oral_warning", "Звільнено від відповідальності з усним зауваженням"),
    ]

    APPEAL_RESULT_CHOICES = [
        ("", "---------"),
        ("returned_without_consideration", "Повернуто апеляційну скаргу без розгляду"),
        ("unchanged", "Залишено рішення / постанову без змін"),
        ("cancelled_full", "Скасовано рішення / постанову повністю"),
        ("cancelled_part_new", "Скасовано частково та ухвалено нове рішення у відповідній частині"),
        ("cancelled_closed", "Скасовано рішення / постанову та закрито провадження"),
        ("cancelled_left_without", "Скасовано рішення та залишено позов / заяву без розгляду"),
        ("changed", "Змінено рішення / постанову суду першої інстанції"),
        ("new_review", "Скасовано рішення та направлено справу на новий розгляд"),
        ("criminal_sentence_changed", "Вирок змінено"),
        ("criminal_sentence_cancelled", "Вирок скасовано"),
        ("admin_offense_cancelled_closed", "Постанову у справі про адмінправопорушення скасовано, провадження закрито"),
        ("admin_offense_changed", "Постанову у справі про адмінправопорушення змінено"),
    ]

    CASSATION_RESULT_CHOICES = [
        ("", "---------"),
        ("returned_without_consideration", "Повернуто касаційну скаргу без розгляду"),
        ("unchanged", "Залишено рішення / постанову без змін"),
        ("cancelled_full", "Скасовано рішення / постанову повністю"),
        ("cancelled_part_new", "Скасовано частково та ухвалено нове рішення у відповідній частині"),
        ("cancelled_closed", "Скасовано рішення / постанову та закрито провадження"),
        ("cancelled_left_without", "Скасовано рішення та залишено позов / заяву без розгляду"),
        ("changed", "Змінено рішення / постанову"),
        ("new_review", "Скасовано рішення та направлено справу на новий розгляд"),
        ("criminal_sentence_changed", "Вирок змінено"),
        ("criminal_sentence_cancelled", "Вирок скасовано"),
        ("admin_offense_cancelled_closed", "Постанову у справі про адмінправопорушення скасовано, провадження закрито"),
        ("admin_offense_changed", "Постанову у справі про адмінправопорушення змінено"),
    ]

    SERVICE_TYPE_CHOICES = [
        ("full_case", "Повноцінне ведення справи"),
        ("single_document", "Разове складення документа"),
        ("claim", "Позовна заява"),
        ("court_order", "Судовий наказ"),
        ("application", "Заява"),
        ("other", "Інше"),
    ]

    ENFORCEMENT_CHOICES = [
        ("no", "Ні"),
        ("open", "Відкрите"),
        ("completed", "Завершене"),
    ]

    case_type = models.CharField(
        max_length=20,
        choices=CASE_TYPE_CHOICES,
        default="contract",
        verbose_name="Тип судової справи",
    )

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="court_cases",
        null=True,
        blank=True,
        verbose_name="Досьє клієнта",
    )

    contract = models.ForeignKey(
        Contract,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="court_cases",
        verbose_name="Договір",
    )

    intake = models.ForeignKey(
        Intake,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="court_cases",
        verbose_name="Разова послуга",
    )

    service_type = models.CharField(max_length=50, choices=SERVICE_TYPE_CHOICES, default="full_case", verbose_name="Тип послуги")
    service_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name="Вартість разової послуги")
    service_paid = models.BooleanField(default=False, verbose_name="Разова послуга оплачена")

    case_number = models.PositiveIntegerField(blank=True, null=True, verbose_name="Технічний номер судової справи")
    case_sequence = models.PositiveIntegerField(blank=True, null=True, verbose_name="Порядковий номер судової справи")

    court_case_number = models.CharField(max_length=100, blank=True, verbose_name="Номер судової справи")
    subject = models.CharField(max_length=300, verbose_name="Предмет справи")
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="civil", verbose_name="Категорія справи")

    is_non_property_claim = models.BooleanField(default=False, verbose_name="Позов немайнового характеру")
    claim_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True, verbose_name="Ціна позову")

    court_name = models.CharField(max_length=300, blank=True, verbose_name="Найменування суду")
    judge_name = models.CharField(max_length=200, blank=True, verbose_name="Склад суду / суддя")
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="pozivach", verbose_name="Процесуальний статус")
    stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default="first_instance", verbose_name="Стадія справи")
    result = models.CharField(max_length=80, choices=RESULT_CHOICES, default="in_progress", verbose_name="Результат")

    open_date = models.DateField(blank=True, null=True, verbose_name="Дата відкриття провадження")
    next_hearing = models.DateField(blank=True, null=True, verbose_name="Наступне судове засідання")
    deadline = models.DateField(blank=True, null=True, verbose_name="Дата ухвалення рішення")
    date_closed = models.DateField(blank=True, null=True, verbose_name="Дата завершення справи")

    appeal_court_name = models.CharField(max_length=300, blank=True, verbose_name="Найменування апеляційного суду")
    appeal_judge_name = models.CharField(max_length=200, blank=True, verbose_name="Головуючий суддя")
    appeal_filed_date = models.DateField(blank=True, null=True, verbose_name="Дата подання апеляції")
    appeal_open_date = models.DateField(blank=True, null=True, verbose_name="Дата відкриття апеляційного провадження")
    appeal_review_date = models.DateField(blank=True, null=True, verbose_name="Розглянуто")
    appeal_result = models.CharField(max_length=80, choices=APPEAL_RESULT_CHOICES, blank=True, default="", verbose_name="Результат")

    cassation_court_name = models.CharField(max_length=300, blank=True, verbose_name="Найменування касаційного суду")
    cassation_judge_name = models.CharField(max_length=200, blank=True, verbose_name="Головуючий суддя")
    cassation_filed_date = models.DateField(blank=True, null=True, verbose_name="Дата подання касаційної скарги")
    cassation_open_date = models.DateField(blank=True, null=True, verbose_name="Дата відкриття касаційного провадження")
    cassation_review_date = models.DateField(blank=True, null=True, verbose_name="Розглянуто")
    cassation_result = models.CharField(max_length=80, choices=CASSATION_RESULT_CHOICES, blank=True, default="", verbose_name="Результат")

    court_fee_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, verbose_name="Судовий збір / судові витрати")
    court_fee_paid = models.BooleanField(default=False, verbose_name="Судовий збір оплачено")
    court_fee_payment_date = models.DateField(blank=True, null=True, verbose_name="Дата оплати судового збору")
    court_fee_note = models.TextField(blank=True, verbose_name="Примітка щодо судового збору")

    enforcement_status = models.CharField(max_length=20, choices=ENFORCEMENT_CHOICES, default="no", verbose_name="Виконавче провадження")
    enforcement_number = models.CharField(max_length=100, blank=True, verbose_name="Номер виконавчого провадження")

    archive_status = models.CharField(max_length=20, choices=ARCHIVE_CHOICES, default="active", verbose_name="Статус справи")
    is_archived = models.BooleanField(default=False, verbose_name="Архівна справа")
    lawyer = models.CharField(max_length=100, default="Юрій Станько", verbose_name="Відповідальний адвокат")
    folder_path = models.CharField(max_length=500, blank=True, verbose_name="Папка судової справи")
    note = models.TextField(blank=True, verbose_name="Примітка")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["case_type", "client", "intake", "case_sequence"]
        verbose_name = "Судова справа"
        verbose_name_plural = "Судові справи"

    def clean(self):
        super().clean()
        if self.case_type == "contract" and not self.contract:
            raise ValidationError({"contract": "Для судової справи за договором потрібно вибрати договір."})
        if self.case_type == "service":
            if not self.intake:
                raise ValidationError({"intake": "Для судової справи за разовою послугою потрібно вибрати разову послугу."})
            if self.intake and self.intake.intake_type != "single_service":
                raise ValidationError({"intake": "Судову справу без договору можна створити тільки за разовою послугою."})

    def case_code(self):
        if self.case_type == "service" and self.intake:
            base = self.intake.code()
            sequence = self.case_sequence or 1
            if "/" in base:
                prefix, year = base.rsplit("/", 1)
                return f"{prefix}-С{sequence}/{year}"
            return f"{base}-С{sequence}"

        if self.client and self.client.client_number:
            return NumberingService.court_case_number(self.client.client_number, self.case_sequence or 1)
        return ""

    def subject_display_name(self):
        if self.client:
            try:
                return self.client.subject_name()
            except Exception:
                return str(self.client)
        if self.intake:
            return self.intake.person_full_name()
        return ""

    def claim_amount_display(self):
        if self.is_non_property_claim:
            return "Позов немайнового характеру"
        if self.claim_amount:
            return f"{self.claim_amount} грн"
        return ""

    def sync_payments(self):
        """Синхронізує фінансові реквізити судової справи з єдиним реєстром Payment."""
        try:
            from payments.models import Payment
        except Exception:
            return

        # Разова послуга, з якої створено судову справу: платіж має бути один,
        # але після створення справи він прив'язується ще й до цієї справи.
        if self.case_type == "service" and self.intake:
            amount = self.service_price or self.intake.price
            if amount:
                Payment.objects.update_or_create(
                    source_app="intakes",
                    source_id=self.intake_id,
                    payment_type="single_service",
                    defaults={
                        "client": self.client,
                        "case": self,
                        "intake": self.intake,
                        "payment_date": self.intake.date,
                        "amount": amount,
                        "status": "paid" if (self.service_paid or self.intake.is_paid) else "unpaid",
                        "note": f"Автоматично створено з разової послуги {self.intake.code()}: {self.subject}",
                    },
                )

        # Судовий збір / судові витрати не є доходом бюро, але обліковуються окремо.
        if self.court_fee_amount:
            Payment.objects.update_or_create(
                source_app="cases_court_fee",
                source_id=self.pk,
                payment_type="court_fee",
                defaults={
                    "client": self.client,
                    "case": self,
                    "intake": self.intake,
                    "payment_date": self.court_fee_payment_date or self.open_date or timezone.localdate(),
                    "amount": self.court_fee_amount,
                    "status": "paid" if self.court_fee_paid else "unpaid",
                    "note": self.court_fee_note or f"Судовий збір / судові витрати по справі {self.case_code()}",
                },
            )
        else:
            Payment.objects.filter(
                source_app="cases_court_fee",
                source_id=self.pk,
                payment_type="court_fee",
            ).delete()

    def save(self, *args, **kwargs):
        if self.contract:
            self.case_type = "contract"
            self.client = self.contract.client

        if self.case_type == "service" and self.intake:
            self.contract = None
            if self.intake.client and not self.client_id:
                self.client = self.intake.client
            if self.service_type == "full_case":
                self.service_type = "single_document"
            if self.service_price is None:
                self.service_price = self.intake.price
            self.service_paid = bool(self.intake.is_paid)

        if self.case_sequence is None:
            if self.case_type == "service" and self.intake:
                filters = {"case_type": "service", "intake": self.intake}
            else:
                filters = {"case_type": "contract", "client": self.client}

            self.case_sequence = NumberingService.next_sequence(
                model=Case,
                sequence_field="case_sequence",
                filters=filters,
                exclude_pk=self.pk,
                start=1,
            )

        if self.case_number is None:
            last_case = Case.objects.order_by("-case_number").first()
            self.case_number = (last_case.case_number + 1) if last_case and last_case.case_number else 1

        super().save(*args, **kwargs)

        expected_path = str(FolderService.create_case_folder(self))
        if self.folder_path != expected_path:
            self.folder_path = expected_path
            super().save(update_fields=["folder_path"])

        self.sync_payments()

    def total_contract_amount(self):
        return sum(
            payment.amount or Decimal("0.00")
            for payment in self.payments.exclude(payment_type="court_fee")
        )

    def total_paid(self):
        return sum(
            payment.amount or Decimal("0.00")
            for payment in self.payments.filter(status="paid").exclude(payment_type="court_fee")
        )

    def debt(self):
        debt = self.total_contract_amount() - self.total_paid()
        return debt if debt > 0 else Decimal("0.00")

    def court_fee_display(self):
        if not self.court_fee_amount:
            return ""
        status = "оплачено" if self.court_fee_paid else "не оплачено"
        return f"{self.court_fee_amount} грн, {status}"

    def __str__(self):
        return f"Судова справа {self.case_code()}"

class CaseParticipant(models.Model):
    """Учасник судової справи для обкладинки, дорожньої карти справи та майбутнього Document Builder."""

    PARTICIPANT_TYPE_CHOICES = [
        ("person", "Фізична особа"),
        ("company", "Юридична особа"),
    ]

    PROCEDURAL_STATUS_CHOICES = [
        ("pozivach", "Позивач"),
        ("vidpovidach", "Відповідач"),
        ("tretya_osoba", "Третя особа"),
        ("tretya_osoba_no_claims", "Третя особа без самостійних вимог"),
        ("tretya_osoba_claims", "Третя особа із самостійними вимогами"),
        ("zaiavnyk", "Заявник"),
        ("zainteresovana_osoba", "Заінтересована особа"),
        ("borzhnyk", "Боржник"),
        ("stiahuvach", "Стягувач"),
        ("skarzhnyk", "Скаржник"),
        ("pidozriuvanyi", "Підозрюваний"),
        ("obvynuvachenyi", "Обвинувачений"),
        ("zasudzhenyi", "Засуджений"),
        ("poterpilyi", "Потерпілий"),
        ("svidok", "Свідок"),
        ("expert", "Експерт"),
        ("representative", "Представник"),
        ("admin_liability_person", "Особа, яка притягується до адміністративної відповідальності"),
        ("authority", "Орган / установа"),
        ("other", "Інший статус"),
    ]

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="participants",
        verbose_name="Судова справа",
    )
    participant_type = models.CharField(
        max_length=20,
        choices=PARTICIPANT_TYPE_CHOICES,
        default="person",
        verbose_name="Тип учасника",
    )

    full_name = models.CharField(max_length=300, blank=True, verbose_name="ПІБ фізичної особи")
    company_name = models.CharField(max_length=300, blank=True, verbose_name="Найменування юридичної особи")
    birth_date = models.DateField(blank=True, null=True, verbose_name="Дата народження")
    tax_number = models.CharField(max_length=20, blank=True, verbose_name="РНОКПП")
    edrpou = models.CharField(max_length=20, blank=True, verbose_name="ЄДРПОУ")
    address = models.CharField(max_length=500, blank=True, verbose_name="Адреса / місцезнаходження")
    phone = models.CharField(max_length=50, blank=True, verbose_name="Телефон")
    email = models.EmailField(blank=True, verbose_name="Електронна пошта")
    procedural_status = models.CharField(
        max_length=60,
        choices=PROCEDURAL_STATUS_CHOICES,
        default="vidpovidach",
        verbose_name="Процесуальний статус",
    )
    custom_procedural_status = models.CharField(
        max_length=120,
        blank=True,
        verbose_name="Інший / уточнений процесуальний статус",
    )
    note = models.TextField(blank=True, verbose_name="Примітка")
    sort_order = models.PositiveIntegerField(default=1, verbose_name="Порядок")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Учасник судової справи"
        verbose_name_plural = "Учасники судової справи"
        indexes = [
            models.Index(fields=["case", "sort_order"]),
            models.Index(fields=["full_name"]),
            models.Index(fields=["company_name"]),
            models.Index(fields=["tax_number"]),
            models.Index(fields=["edrpou"]),
        ]

    def participant_name(self):
        if self.participant_type == "company":
            return self.company_name or self.full_name or "Юридична особа"
        return self.full_name or self.company_name or "Фізична особа"

    def participant_identifier(self):
        if self.participant_type == "company":
            return self.edrpou or ""
        return self.tax_number or ""

    def procedural_status_display(self):
        if self.custom_procedural_status:
            return self.custom_procedural_status
        try:
            return self.get_procedural_status_display()
        except Exception:
            return self.procedural_status or ""

    def __str__(self):
        status = self.procedural_status_display()
        name = self.participant_name()
        return f"{name} — {status}" if status else name

