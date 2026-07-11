from django.core.exceptions import ValidationError
from django.db import models

from clients.models import Client
from services.numbering_service import NumberingService
from services.folder_service import FolderService


class Contract(models.Model):
    STATUS_CHOICES = [
        ("active", "Діючий"),
        ("completed", "Виконаний"),
        ("terminated", "Розірваний"),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="contracts", verbose_name="Досьє клієнта")

    contract_number = models.PositiveIntegerField(unique=True, blank=True, null=True, verbose_name="Технічний номер договору")
    contract_year = models.PositiveIntegerField(blank=True, null=True, verbose_name="Рік договору")
    contract_sequence = models.PositiveIntegerField(blank=True, null=True, verbose_name="Порядковий номер договору по досьє")

    contract_date = models.DateField(verbose_name="Дата договору")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active", verbose_name="Статус")
    folder_path = models.CharField(max_length=500, blank=True, verbose_name="Папка договору")
    note = models.TextField(blank=True, verbose_name="Примітка")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-contract_year", "-contract_sequence"]
        constraints = [
            models.UniqueConstraint(
                fields=["client", "contract_year", "contract_sequence"],
                name="unique_contract_sequence_per_dossier_year"
            )
        ]
        verbose_name = "Договір"
        verbose_name_plural = "Договори"

    def clean(self):
        super().clean()

        if self.client and self.contract_year and self.contract_sequence:
            duplicate = Contract.objects.filter(
                client=self.client,
                contract_year=self.contract_year,
                contract_sequence=self.contract_sequence,
            )

            if self.pk:
                duplicate = duplicate.exclude(pk=self.pk)

            if duplicate.exists():
                raise ValidationError({
                    "contract_sequence": (
                        f"Договір №{self.contract_code()} вже існує для цього досьє."
                    )
                })

    def contract_code(self):
        return NumberingService.contract_number(
            self.client.client_number if self.client else None,
            self.contract_year,
            self.contract_sequence or 1,
        )

    def save(self, *args, **kwargs):
        if self.contract_year is None and self.contract_date:
            self.contract_year = self.contract_date.year

        if self.contract_sequence is None:
            self.contract_sequence = NumberingService.next_sequence(
                model=Contract,
                sequence_field="contract_sequence",
                filters={"client": self.client, "contract_year": self.contract_year},
                exclude_pk=self.pk,
                start=1,
            )

        if self.contract_number is None:
            self.contract_number = NumberingService.next_available_number(
                model=Contract,
                number_field="contract_number",
                start=1,
                exclude_pk=self.pk,
            )

        self.full_clean()

        super().save(*args, **kwargs)

        if self.client and self.client.folder_path:
            expected_path = str(FolderService.create_contract_folder(self))
            if self.folder_path != expected_path:
                self.folder_path = expected_path
                super().save(update_fields=["folder_path"])

    def financial_history_payments(self, include_court_fee=True):
        """
        Повертає всі платежі клієнта, які відображаються у фінансовій історії договору.

        Договір у SLS є безстроковою фінансовою основою взаємовідносин із клієнтом,
        тому в договорі показуються платежі за консультації, разові послуги, судові
        справи та інші юридичні дії цього клієнта. Джерелом даних залишається Payment.
        """
        if not self.client_id:
            from payments.models import Payment
            return Payment.objects.none()

        payments = self.client.payments.select_related(
            "client",
            "case",
            "case__client",
            "case__intake",
            "intake",
            "intake__client",
        ).order_by("-payment_date", "-id")

        if not include_court_fee:
            payments = payments.exclude(payment_type="court_fee")

        return payments

    def total_amount(self):
        return sum(
            payment.amount or 0
            for payment in self.financial_history_payments(include_court_fee=False)
        )

    def total_paid(self):
        return sum(
            payment.amount or 0
            for payment in self.financial_history_payments(include_court_fee=False).filter(status="paid")
        )

    def total_unpaid(self):
        return sum(
            payment.amount or 0
            for payment in self.financial_history_payments(include_court_fee=False).filter(status="unpaid")
        )

    def court_fee_total(self):
        return sum(
            payment.amount or 0
            for payment in self.financial_history_payments(include_court_fee=True).filter(payment_type="court_fee")
        )

    def last_paid_payment(self):
        return self.financial_history_payments(include_court_fee=False).filter(status="paid").first()

    def debt(self):
        debt = self.total_amount() - self.total_paid()
        return debt if debt > 0 else 0

    def __str__(self):
        client_name = self.client.subject_name() if hasattr(self.client, "subject_name") else str(self.client)
        return f"Договір №{self.contract_code()} - {client_name}"
