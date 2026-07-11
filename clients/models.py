from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from services.numbering_service import NumberingService
from services.folder_service import FolderService


class Client(models.Model):
    CLIENT_TYPE_CHOICES = [
        ("person", "Фізична особа"),
        ("fop", "Фізична особа-підприємець (ФОП)"),
        ("company", "Юридична особа"),
    ]

    client_number = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name="Номер досьє"
    )

    client_year = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name="Рік створення досьє"
    )

    dossier_date = models.DateField(
        blank=True,
        null=True,
        verbose_name="Дата створення досьє"
    )

    client_type = models.CharField(
        max_length=20,
        choices=CLIENT_TYPE_CHOICES,
        default="person",
        verbose_name="Тип клієнта"
    )

    last_name = models.CharField(max_length=100, blank=True, verbose_name="Прізвище")
    first_name = models.CharField(max_length=100, blank=True, verbose_name="Ім'я")
    middle_name = models.CharField(max_length=100, blank=True, verbose_name="По батькові")

    birth_date = models.DateField(blank=True, null=True, verbose_name="Дата народження")
    tax_number = models.CharField(max_length=20, blank=True, verbose_name="РНОКПП")

    registered_region = models.CharField(max_length=100, blank=True, verbose_name="Область (реєстрація)")
    registered_district = models.CharField(max_length=100, blank=True, verbose_name="Район (реєстрація)")
    registered_city = models.CharField(max_length=100, blank=True, verbose_name="Населений пункт (реєстрація)")
    registered_street = models.CharField(max_length=200, blank=True, verbose_name="Вулиця (реєстрація)")
    registered_house = models.CharField(max_length=20, blank=True, verbose_name="Будинок (реєстрація)")
    registered_apartment = models.CharField(max_length=20, blank=True, verbose_name="Квартира (реєстрація)")
    registered_zip_code = models.CharField(max_length=10, blank=True, verbose_name="Поштовий індекс (реєстрація)")

    same_address = models.BooleanField(default=True, verbose_name="Фактичне місце проживання збігається із зареєстрованим")
    actual_region = models.CharField(max_length=100, blank=True, verbose_name="Область (фактична)")
    actual_district = models.CharField(max_length=100, blank=True, verbose_name="Район (фактичний)")
    actual_city = models.CharField(max_length=100, blank=True, verbose_name="Населений пункт (фактичний)")
    actual_street = models.CharField(max_length=200, blank=True, verbose_name="Вулиця (фактична)")
    actual_house = models.CharField(max_length=20, blank=True, verbose_name="Будинок (фактичний)")
    actual_apartment = models.CharField(max_length=20, blank=True, verbose_name="Квартира (фактична)")
    actual_zip_code = models.CharField(max_length=10, blank=True, verbose_name="Поштовий індекс (фактичний)")

    passport = models.CharField(max_length=50, blank=True, verbose_name="Паспорт")
    phone = models.CharField(max_length=30, blank=True, verbose_name="Телефон")
    phone_extra = models.CharField(max_length=20, blank=True, verbose_name="Додатковий телефон")
    email = models.EmailField(blank=True, verbose_name="Email")

    is_idp = models.BooleanField(default=False, verbose_name="ВПО")
    is_ubd = models.BooleanField(default=False, verbose_name="УБД")
    is_pensioner = models.BooleanField(default=False, verbose_name="Пенсіонер")
    is_military = models.BooleanField(default=False, verbose_name="Військовослужбовець")
    is_disabled = models.BooleanField(default=False, verbose_name="Особа з інвалідністю")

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

    SOURCE_CHOICES = [
        ("recommendation", "Рекомендація"),
        ("facebook", "Facebook"),
        ("instagram", "Instagram"),
        ("youtube", "YouTube"),
        ("tiktok", "TikTok"),
        ("google", "Google"),
        ("viber", "Viber"),
        ("telegram", "Telegram"),
        ("phone", "Телефон"),
        ("other", "Інше"),
    ]
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="recommendation", verbose_name="Джерело звернення")

    iban = models.CharField(max_length=50, blank=True, verbose_name="IBAN")
    bank_name = models.CharField(max_length=200, blank=True, verbose_name="Банк")
    note = models.TextField(blank=True, verbose_name="Примітка")

    folder_path = models.CharField(max_length=500, blank=True, verbose_name="Папка досьє")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-client_number"]
        constraints = [
            models.UniqueConstraint(fields=["client_number"], name="unique_dossier_number")
        ]
        verbose_name = "Досьє клієнта"
        verbose_name_plural = "Досьє клієнтів"

    def clean(self):
        super().clean()

        if self.client_number:
            duplicate = Client.objects.filter(client_number=self.client_number)

            if self.pk:
                duplicate = duplicate.exclude(pk=self.pk)

            if duplicate.exists():
                raise ValidationError({
                    "client_number": f"Досьє №{self.client_number:04d} вже існує."
                })

    def dossier_number(self):
        if self.client_number:
            return NumberingService.dossier_number(self.client_number)
        return ""

    def person_full_name(self):
        return f"{self.last_name} {self.first_name} {self.middle_name}".strip()

    def company_representative_full_name(self):
        return f"{self.company_representative_last_name} {self.company_representative_first_name} {self.company_representative_middle_name}".strip()

    def subject_name(self):
        if self.client_type == "company":
            return self.company_name or self.person_full_name()
        if self.client_type == "fop":
            name = self.person_full_name()
            return f"ФОП {name}" if name else "ФОП"
        return self.person_full_name()

    def subject_identifier(self):
        if self.client_type == "company":
            return self.company_edrpou or ""
        return self.tax_number or ""

    def save(self, *args, **kwargs):
        if self.dossier_date is None:
            self.dossier_date = timezone.localdate()

        if self.client_year is None:
            self.client_year = self.dossier_date.year

        if self.client_number is None:
            self.client_number = NumberingService.next_available_number(
                model=Client,
                number_field="client_number",
                start=1,
                exclude_pk=self.pk,
            )

        self.full_clean()

        super().save(*args, **kwargs)

        if not self.folder_path:
            self.folder_path = str(FolderService.create_client_folder(self))
            super().save(update_fields=["folder_path"])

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

    def __str__(self):
        return f"{self.dossier_number()} - {self.subject_name()}".strip()
