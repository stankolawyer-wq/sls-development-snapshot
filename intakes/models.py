import posixpath
import re
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models

from clients.models import Client
from services.numbering_service import NumberingService
from services.folder_service import FolderService


intake_storage = FileSystemStorage(
    location=settings.SLS_ROOT,
    base_url="/sls-files/"
)


def clean_filename(filename):
    path = Path(filename)
    suffix = path.suffix.lower()

    name = path.stem
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    name = re.sub(r"\s+", "_", name)
    name = name[:45]

    return f"{name}{suffix}"


def relative_to_sls_root(folder_path):
    try:
        root = Path(settings.SLS_ROOT).resolve()
        folder = Path(folder_path).resolve()
        relative = folder.relative_to(root)
        return posixpath.join(*relative.parts)
    except Exception:
        return ""


class Intake(models.Model):
    INTAKE_TYPE_CHOICES = [
        ("consultation", "Консультація"),
        ("single_service", "Разова послуга"),
        ("court_case", "Судова справа"),
    ]

    SOURCE_CHOICES = [
        ("phone", "Телефон"),
        ("viber", "Viber"),
        ("telegram", "Telegram"),
        ("facebook", "Facebook"),
        ("instagram", "Instagram"),
        ("recommendation", "Рекомендація"),
        ("personal", "Особисто"),
        ("other", "Інше"),
    ]

    STATUS_CHOICES = [
        ("new", "Нове"),
        ("in_progress", "В роботі"),
        ("waiting_documents", "Очікуються документи"),
        ("waiting_payment", "Очікується оплата"),
        ("converted_to_case", "Створено справу"),
        ("completed", "Завершено"),
        ("refused", "Відмова"),
    ]

    RESULT_CHOICES = [
        ("planned", "Заплановано"),
        ("held", "Відбулась / виконано"),
        ("not_held", "Не відбулась"),
        ("rescheduled", "Перенесено"),
        ("cancelled", "Скасовано"),
    ]

    CLIENT_TYPE_CHOICES = Client.CLIENT_TYPE_CHOICES

    intake_number = models.PositiveIntegerField(blank=True, null=True, verbose_name="Номер звернення")
    intake_year = models.PositiveIntegerField(blank=True, null=True, verbose_name="Рік звернення")

    consultation_number = models.PositiveIntegerField(blank=True, null=True, verbose_name="Номер консультації")
    consultation_year = models.PositiveIntegerField(blank=True, null=True, verbose_name="Рік консультації")
    consultation_client_number = models.PositiveIntegerField(blank=True, null=True, verbose_name="Номер досьє для номера консультації")

    service_number = models.PositiveIntegerField(blank=True, null=True, verbose_name="Номер послуги")
    service_year = models.PositiveIntegerField(blank=True, null=True, verbose_name="Рік послуги")
    service_client_number = models.PositiveIntegerField(blank=True, null=True, verbose_name="Номер досьє для номера послуги")

    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Досьє клієнта")
    use_existing_client_data = models.BooleanField(default=True, verbose_name="Підтягувати дані з картки клієнта")

    client_type = models.CharField(max_length=20, choices=CLIENT_TYPE_CHOICES, default="person", verbose_name="Тип особи, яка звернулася")

    requires_document_review = models.BooleanField(default=False, verbose_name="Потребує вивчення документів")

    last_name = models.CharField(max_length=100, blank=True, verbose_name="Прізвище")
    first_name = models.CharField(max_length=100, blank=True, verbose_name="Ім'я")
    middle_name = models.CharField(max_length=100, blank=True, verbose_name="По батькові")
    phone = models.CharField(max_length=30, blank=True, verbose_name="Телефон")
    email = models.EmailField(blank=True, verbose_name="Email")

    fop_registration_date = models.DateField(blank=True, null=True, verbose_name="Дата державної реєстрації ФОП")
    fop_record_number = models.CharField(max_length=100, blank=True, verbose_name="Номер запису в ЄДР щодо ФОП")
    fop_kved = models.TextField(blank=True, verbose_name="КВЕД / види діяльності ФОП")
    fop_tax_address = models.CharField(max_length=500, blank=True, verbose_name="Податкова адреса ФОП")

    company_name = models.CharField(max_length=300, blank=True, verbose_name="Найменування юридичної особи")
    company_edrpou = models.CharField(max_length=20, blank=True, verbose_name="Код ЄДРПОУ")
    company_address = models.CharField(max_length=500, blank=True, verbose_name="Місцезнаходження юридичної особи")
    company_representative_last_name = models.CharField(max_length=100, blank=True, verbose_name="Прізвище керівника / представника")
    company_representative_first_name = models.CharField(max_length=100, blank=True, verbose_name="Ім'я керівника / представника")
    company_representative_middle_name = models.CharField(max_length=100, blank=True, verbose_name="По батькові керівника / представника")
    company_representative_position = models.CharField(max_length=200, blank=True, verbose_name="Посада / статус представника")
    company_representative_basis = models.CharField(max_length=300, blank=True, verbose_name="Підстава представництва")

    intake_type = models.CharField(max_length=30, choices=INTAKE_TYPE_CHOICES, default="consultation", verbose_name="Тип звернення")
    source = models.CharField(max_length=30, choices=SOURCE_CHOICES, default="phone", verbose_name="Джерело звернення")
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="new", verbose_name="Статус")

    result = models.CharField(max_length=30, choices=RESULT_CHOICES, default="planned", verbose_name="Результат")
    result_note = models.TextField(blank=True, verbose_name="Примітка щодо результату")

    date = models.DateField(verbose_name="Дата звернення")
    deadline = models.DateField(null=True, blank=True, verbose_name="Дата виконання / консультації")
    deadline_time = models.TimeField(null=True, blank=True, verbose_name="Час виконання / консультації")

    title = models.CharField(max_length=255, verbose_name="Коротка назва")
    description = models.TextField(blank=True, verbose_name="Суть звернення")

    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Вартість")
    is_paid = models.BooleanField(default=False, verbose_name="Оплачено")

    folder_path = models.CharField(max_length=500, blank=True, verbose_name="Папка звернення")
    note = models.TextField(blank=True, verbose_name="Примітка")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-intake_year", "-intake_number"]
        verbose_name = "Звернення"
        verbose_name_plural = "Звернення"

    def person_full_name(self):
        if self.client:
            return self.client.subject_name()

        if self.client_type == "company":
            return self.company_name or "Юридична особа"

        name = f"{self.last_name} {self.first_name} {self.middle_name}".strip()
        if self.client_type == "fop" and name:
            return f"ФОП {name}"
        return name

    def intake_type_display_extended(self):
        label = self.get_intake_type_display()
        if self.intake_type == "consultation" and self.requires_document_review:
            return f"{label} з вивченням документів"
        return label

    def code(self):
        if self.intake_type == "consultation" and self.consultation_number:
            return NumberingService.consultation_number(self.consultation_number, self.consultation_year or self.intake_year, self.consultation_client_number)

        if self.intake_type == "single_service" and self.service_number:
            return NumberingService.service_number(self.service_number, self.service_year or self.intake_year, self.service_client_number)

        return NumberingService.intake_number(self.intake_number, self.intake_year)

    def copy_client_data(self):
        if not self.client:
            return

        self.client_type = self.client.client_type
        self.last_name = self.client.last_name
        self.first_name = self.client.first_name
        self.middle_name = self.client.middle_name
        self.phone = self.client.phone
        self.email = self.client.email

        self.fop_registration_date = self.client.fop_registration_date
        self.fop_record_number = self.client.fop_record_number
        self.fop_kved = self.client.fop_kved
        self.fop_tax_address = self.client.fop_tax_address

        self.company_name = self.client.company_name
        self.company_edrpou = self.client.company_edrpou
        self.company_address = self.client.company_address
        self.company_representative_last_name = self.client.company_representative_last_name
        self.company_representative_first_name = self.client.company_representative_first_name
        self.company_representative_middle_name = self.client.company_representative_middle_name
        self.company_representative_position = self.client.company_representative_position
        self.company_representative_basis = self.client.company_representative_basis

    def sync_payment(self):
        """Синхронізує оплату консультації / разової послуги з єдиним фінансовим реєстром Payment."""
        if self.intake_type not in ["consultation", "single_service"]:
            return

        try:
            from payments.models import Payment
        except Exception:
            return

        payment_type = "consultation" if self.intake_type == "consultation" else "single_service"

        if not self.price:
            Payment.objects.filter(
                source_app="intakes",
                source_id=self.pk,
                payment_type=payment_type,
            ).delete()
            return

        Payment.objects.update_or_create(
            source_app="intakes",
            source_id=self.pk,
            payment_type=payment_type,
            defaults={
                "client": self.client,
                "intake": self,
                "case": self.court_cases.first() if hasattr(self, "court_cases") else None,
                "payment_date": self.date,
                "amount": self.price,
                "status": "paid" if self.is_paid else "unpaid",
                "note": f"Автоматично створено зі звернення {self.code()}: {self.title}",
            },
        )

    def save(self, *args, **kwargs):
        if self.intake_year is None:
            self.intake_year = NumberingService.current_year()

        if self.intake_number is None:
            self.intake_number = NumberingService.next_year_number(Intake, "intake_number", "intake_year", self.intake_year, start=1)

        if self.intake_type == "consultation":
            if self.consultation_year is None:
                self.consultation_year = self.deadline.year if self.deadline else self.intake_year

            if self.consultation_number is None:
                self.consultation_number = NumberingService.next_year_number(
                    Intake,
                    "consultation_number",
                    "consultation_year",
                    self.consultation_year,
                    filters={"intake_type": "consultation", "consultation_number__isnull": False},
                    start=1
                )
                if self.client and self.client.client_number:
                    self.consultation_client_number = self.client.client_number

        if self.intake_type == "single_service":
            if self.service_year is None:
                self.service_year = self.deadline.year if self.deadline else self.intake_year

            if self.service_number is None:
                self.service_number = NumberingService.next_year_number(
                    Intake,
                    "service_number",
                    "service_year",
                    self.service_year,
                    filters={"intake_type": "single_service", "service_number__isnull": False},
                    start=1
                )
                if self.client and self.client.client_number:
                    self.service_client_number = self.client.client_number

        if self.client and self.use_existing_client_data:
            self.copy_client_data()

        super().save(*args, **kwargs)

        if not self.folder_path and self.intake_type in ["consultation", "single_service"]:
            self.folder_path = str(FolderService.intake_folder(self))
            super().save(update_fields=["folder_path"])

        self.sync_payment()

    def __str__(self):
        return f"{self.code()} - {self.person_full_name()} - {self.title}"


def intake_document_upload_path(instance, filename):
    filename = clean_filename(filename)

    intake = instance.intake
    target_folder = "Складений документ" if instance.document_kind == "result" else "Надані документи"

    if intake.folder_path:
        relative_folder = relative_to_sls_root(intake.folder_path)

        if relative_folder:
            return posixpath.join(relative_folder, target_folder, filename)

    return posixpath.join("Звернення", f"З-{intake.intake_number:04d}-{intake.intake_year}", target_folder, filename)


class IntakeDocument(models.Model):
    DOCUMENT_KIND_CHOICES = [
        ("provided", "Наданий документ"),
        ("result", "Складений документ"),
    ]

    intake = models.ForeignKey(Intake, on_delete=models.CASCADE, related_name="documents", verbose_name="Звернення")
    document_kind = models.CharField(max_length=20, choices=DOCUMENT_KIND_CHOICES, default="provided", verbose_name="Категорія документа")
    title = models.CharField(max_length=255, verbose_name="Назва документа")
    file = models.FileField(storage=intake_storage, upload_to=intake_document_upload_path, max_length=1000, verbose_name="Файл")
    note = models.TextField(blank=True, verbose_name="Примітка")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Документ звернення"
        verbose_name_plural = "Документи звернення"

    def __str__(self):
        return self.title
