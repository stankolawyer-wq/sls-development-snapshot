from django.db import models
from django.urls import reverse, NoReverseMatch

from clients.models import Client
from cases.models import Case


class CalendarEvent(models.Model):
    EVENT_TYPE_CHOICES = [
        ("hearing", "Судове засідання"),
        ("task", "Завдання"),
        ("consultation", "Консультація"),
        ("service", "Разова послуга"),
        ("payment", "Оплата"),
        ("contract", "Договір"),
        ("document_deadline", "Строк по документу"),
        ("appeal_deadline", "Строк апеляції"),
        ("cassation_deadline", "Строк касації"),
        ("power_of_attorney", "Довіреність"),
        ("birthday", "День народження клієнта"),
        ("custom", "Власне нагадування"),
    ]

    PRIORITY_CHOICES = [
        ("low", "Низький"),
        ("normal", "Звичайний"),
        ("high", "Високий"),
        ("critical", "Критичний"),
    ]

    STATUS_CHOICES = [
        ("active", "Активна"),
        ("done", "Виконана"),
        ("cancelled", "Скасована"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Клієнт",
    )

    case = models.ForeignKey(
        Case,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Справа",
    )

    title = models.CharField(max_length=255, verbose_name="Назва події")
    event_type = models.CharField(max_length=50, choices=EVENT_TYPE_CHOICES, default="custom", verbose_name="Тип події")
    event_date = models.DateField(verbose_name="Дата події")
    event_time = models.TimeField(null=True, blank=True, verbose_name="Час події")
    description = models.TextField(blank=True, verbose_name="Опис")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="normal", verbose_name="Пріоритет")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active", verbose_name="Статус")

    remind_7_days = models.BooleanField(default=False, verbose_name="Нагадати за 7 днів")
    remind_3_days = models.BooleanField(default=True, verbose_name="Нагадати за 3 дні")
    remind_1_day = models.BooleanField(default=True, verbose_name="Нагадати за 1 день")
    remind_today = models.BooleanField(default=True, verbose_name="Нагадати в день події")
    remind_1_hour = models.BooleanField(default=False, verbose_name="Нагадати за 1 годину")

    sent_7_days = models.BooleanField(default=False, verbose_name="Відправлено за 7 днів")
    sent_3_days = models.BooleanField(default=False, verbose_name="Відправлено за 3 дні")
    sent_1_day = models.BooleanField(default=False, verbose_name="Відправлено за 1 день")
    sent_today = models.BooleanField(default=False, verbose_name="Відправлено в день події")
    sent_1_hour = models.BooleanField(default=False, verbose_name="Відправлено за 1 годину")

    source_app = models.CharField(max_length=100, blank=True, verbose_name="Джерело")
    source_id = models.PositiveIntegerField(null=True, blank=True, verbose_name="ID джерела")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["event_date", "event_time"]
        verbose_name = "Подія календаря"
        verbose_name_plural = "Події календаря"

    def __str__(self):
        return f"{self.event_date} - {self.title}"

    def _get_source_object(self):
        """Повертає об'єкт-джерело події без жорсткої залежності календаря від модулів."""
        if not self.source_app or not self.source_id:
            return None

        try:
            if self.source_app == "tasks":
                from tasks.models import Task
                return Task.objects.select_related("client", "case", "intake").filter(pk=self.source_id).first()
            if self.source_app == "intakes":
                from intakes.models import Intake
                return Intake.objects.select_related("client").filter(pk=self.source_id).first()
            if self.source_app == "hearings":
                from hearings.models import Hearing
                return Hearing.objects.select_related("case", "case__client", "case__intake").filter(pk=self.source_id).first()
        except Exception:
            return None
        return None

    def case_identifier(self):
        """Універсальний номер для списку календаря: судова справа / звернення / завдання."""
        if self.case:
            return self.case.court_case_number or self.case.case_code() or "-"

        source = self._get_source_object()
        if source:
            if hasattr(source, "case") and getattr(source, "case", None):
                case = source.case
                return case.court_case_number or case.case_code() or "-"
            if hasattr(source, "related_code"):
                return source.related_code() or "-"
            if hasattr(source, "code"):
                return source.code() or "-"

        return "-"

    def party_name(self):
        if self.client:
            return str(self.client)

        if self.case:
            if self.case.client:
                return str(self.case.client)
            if getattr(self.case, "intake", None):
                return self.case.intake.person_full_name() or str(self.case.intake)

        source = self._get_source_object()
        if source:
            if hasattr(source, "related_subject"):
                return source.related_subject() or "-"
            if hasattr(source, "person_full_name"):
                return source.person_full_name() or str(source)
            if hasattr(source, "client") and getattr(source, "client", None):
                return str(source.client)

        return "-"

    def source_label(self):
        if self.source_app == "tasks":
            return "Завдання"
        if self.source_app == "intakes":
            return "Звернення / консультація / послуга"
        if self.source_app == "hearings":
            return "Судове засідання"
        if self.case:
            return "Судова справа"
        return self.get_event_type_display()

    def related_code(self):
        return self.case_identifier()

    def event_reference(self):
        code = self.case_identifier()
        if code and code != "-":
            return code
        return self.source_label()

    def _court_from_description(self):
        if not self.description:
            return ""
        for line in self.description.splitlines():
            line = line.strip()
            if line.startswith("Суд:"):
                return line.replace("Суд:", "", 1).strip()
        return ""

    def court_name_display(self):
        # Для судових засідань першим пріоритетом є суд конкретного засідання,
        # який CalendarService записує у description.
        court = self._court_from_description()
        if court:
            return court
        if self.case and self.case.court_name:
            return self.case.court_name
        return "-"

    def admin_change_url(self):
        try:
            if self.source_app == "tasks" and self.source_id:
                return reverse("admin:tasks_task_change", args=[self.source_id])
            if self.source_app == "intakes" and self.source_id:
                return reverse("admin:intakes_intake_change", args=[self.source_id])
            if self.source_app == "hearings" and self.source_id:
                return reverse("admin:hearings_hearing_change", args=[self.source_id])
            if self.case:
                return reverse("admin:cases_case_change", args=[self.case.pk])
        except (NoReverseMatch, TypeError, ValueError):
            return ""
        return ""
