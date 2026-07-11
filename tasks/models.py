from django.db import models
from django.utils import timezone

from cases.models import Case
from clients.models import Client
from intakes.models import Intake


class Task(models.Model):
    TASK_TYPE_CHOICES = [
        ("document_review", "Вивчення документів"),
        ("next_consultation", "Наступна консультація"),
        ("prepare_document", "Підготувати документ"),
        ("prepare_claim", "Підготувати позов"),
        ("prepare_application", "Підготувати заяву"),
        ("collect_documents", "Отримати документи від клієнта"),
        ("call_client", "Зателефонувати клієнту"),
        ("payment", "Контроль оплати"),
        ("court", "Суд / процесуальна дія"),
        ("other", "Інше"),
    ]

    PRIORITY_CHOICES = [
        ("low", "Низький"),
        ("medium", "Середній"),
        ("high", "Високий"),
        ("urgent", "Терміново"),
    ]

    STATUS_CHOICES = [
        ("new", "Нове"),
        ("progress", "В роботі"),
        ("waiting", "Очікує"),
        ("done", "Виконано"),
        ("cancelled", "Скасовано"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        related_name="tasks",
        null=True,
        blank=True,
        verbose_name="Досьє клієнта",
    )

    intake = models.ForeignKey(
        Intake,
        on_delete=models.SET_NULL,
        related_name="tasks",
        null=True,
        blank=True,
        verbose_name="Звернення / консультація / послуга",
    )

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="tasks",
        null=True,
        blank=True,
        verbose_name="Судова справа",
    )

    task_type = models.CharField(
        max_length=50,
        choices=TASK_TYPE_CHOICES,
        default="other",
        verbose_name="Тип завдання",
    )

    title = models.CharField(
        max_length=300,
        verbose_name="Назва завдання",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Опис / коментар",
    )

    deadline = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата виконання",
    )

    deadline_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="Час виконання",
    )

    reminder_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата нагадування",
    )

    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default="medium",
        verbose_name="Пріоритет",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="new",
        verbose_name="Статус",
    )

    lawyer = models.CharField(
        max_length=100,
        default="Юрій Станько",
        verbose_name="Відповідальний адвокат",
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Дата виконання фактично",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["status", "deadline", "deadline_time", "-priority"]
        verbose_name = "Завдання"
        verbose_name_plural = "Завдання"

    def __str__(self):
        return self.title

    def related_subject(self):
        if self.case:
            return self.case.subject_display_name() or str(self.case)
        if self.intake:
            return self.intake.person_full_name() or str(self.intake)
        if self.client:
            return self.client.subject_name()
        return ""

    def related_code(self):
        if self.case:
            return self.case.case_code()
        if self.intake:
            return self.intake.code()
        if self.client:
            return self.client.dossier_number()
        return ""

    def source_label(self):
        if self.case:
            return f"Судова справа {self.case.case_code()}"
        if self.intake:
            return self.intake.code()
        if self.client:
            return f"Досьє {self.client.dossier_number()}"
        return ""

    def save(self, *args, **kwargs):
        if self.case:
            if self.case.client and not self.client_id:
                self.client = self.case.client
            if self.case.intake and not self.intake_id:
                self.intake = self.case.intake

        if self.intake and self.intake.client and not self.client_id:
            self.client = self.intake.client

        if self.status == "done" and not self.completed_at:
            self.completed_at = timezone.now()
        elif self.status != "done":
            self.completed_at = None

        super().save(*args, **kwargs)
        self.sync_calendar_event()

    def sync_calendar_event(self):
        from services.calendar_service import CalendarService

        CalendarService.sync_task(self)
