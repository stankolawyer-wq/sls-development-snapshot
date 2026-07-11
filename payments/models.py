from django.db import models
from django.utils import timezone
from django.urls import reverse, NoReverseMatch

from cases.models import Case
from clients.models import Client


class Payment(models.Model):
    PAYMENT_TYPE_CHOICES = [
        ("legal_fee", "Правнича допомога / гонорар"),
        ("advance", "Аванс"),
        ("additional", "Додаткова оплата"),
        ("consultation", "Консультація"),
        ("single_service", "Разова послуга"),
        ("court_fee", "Судовий збір / судові витрати"),
        ("other", "Інше"),
    ]

    STATUS_CHOICES = [
        ("paid", "Оплачено"),
        ("unpaid", "Не оплачено"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Досьє клієнта",
        null=True,
        blank=True,
    )

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Судова справа",
        null=True,
        blank=True,
    )

    intake = models.ForeignKey(
        "intakes.Intake",
        on_delete=models.SET_NULL,
        related_name="payments",
        verbose_name="Звернення / консультація / разова послуга",
        null=True,
        blank=True,
    )

    payment_date = models.DateField(verbose_name="Дата")
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Сума")

    payment_type = models.CharField(
        max_length=30,
        choices=PAYMENT_TYPE_CHOICES,
        default="legal_fee",
        verbose_name="Призначення платежу",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="paid",
        verbose_name="Статус",
    )

    source_app = models.CharField(
        max_length=50,
        blank=True,
        db_index=True,
        verbose_name="Службове джерело",
    )

    source_id = models.PositiveIntegerField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name="ID службового джерела",
    )

    note = models.TextField(blank=True, verbose_name="Примітка")

    class Meta:
        ordering = ["-payment_date", "-id"]
        verbose_name = "Платіж"
        verbose_name_plural = "Платежі"
        indexes = [
            models.Index(fields=["source_app", "source_id"]),
            models.Index(fields=["payment_type", "status"]),
            models.Index(fields=["payment_date"]),
        ]

    @property
    def is_bureau_income(self):
        return self.payment_type != "court_fee"

    def related_party_name(self):
        if self.client:
            return self.client.subject_name()
        if self.case:
            return self.case.subject_display_name()
        if self.intake:
            return self.intake.person_full_name()
        return "—"

    def related_object_code(self):
        if self.case:
            return self.case.case_code() or self.case.court_case_number or "—"
        if self.intake:
            return self.intake.code()
        if self.client:
            return self.client.dossier_number()
        return "—"

    def related_object_label(self):
        if self.case:
            return f"Судова справа {self.related_object_code()}"
        if self.intake:
            return self.intake.code()
        if self.client:
            return f"Досьє {self.client.dossier_number()}"
        return "—"

    def admin_change_url(self):
        try:
            return reverse("admin:payments_payment_change", args=[self.pk]) if self.pk else ""
        except (NoReverseMatch, TypeError, ValueError):
            return ""

    def related_party_admin_url(self):
        try:
            if self.client_id:
                return reverse("admin:clients_client_change", args=[self.client_id])
            if self.case_id and self.case and self.case.client_id:
                return reverse("admin:clients_client_change", args=[self.case.client_id])
            if self.intake_id and self.intake:
                if self.intake.client_id:
                    return reverse("admin:clients_client_change", args=[self.intake.client_id])
                return reverse("admin:intakes_intake_change", args=[self.intake_id])
        except (NoReverseMatch, TypeError, ValueError):
            return ""
        return ""

    def related_object_admin_url(self):
        try:
            if self.case_id:
                return reverse("admin:cases_case_change", args=[self.case_id])
            if self.intake_id:
                return reverse("admin:intakes_intake_change", args=[self.intake_id])
            if self.client_id:
                return reverse("admin:clients_client_change", args=[self.client_id])
        except (NoReverseMatch, TypeError, ValueError):
            return ""
        return ""

    def save(self, *args, **kwargs):
        if self.case:
            if not self.client_id and self.case.client_id:
                self.client = self.case.client
            if not self.intake_id and getattr(self.case, "intake_id", None):
                self.intake = self.case.intake

        if self.intake and not self.client_id and self.intake.client_id:
            self.client = self.intake.client

        if not self.payment_date:
            self.payment_date = timezone.localdate()

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.payment_date} - {self.amount} грн - {self.get_status_display()}"
