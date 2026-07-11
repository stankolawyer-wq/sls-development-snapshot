from django.db import models
from django.conf import settings
from clients.models import Client
from intakes.models import Intake


class LegalService(models.Model):
    SERVICE_TYPE_CHOICES = [
        ("claim", "Позовна заява"),
        ("court_order", "Заява про видачу судового наказу"),
        ("application", "Заява"),
        ("complaint", "Скарга"),
        ("appeal", "Апеляційна скарга"),
        ("cassation", "Касаційна скарга"),
        ("adv_request", "Адвокатський запит"),
        ("legal_opinion", "Правовий висновок"),
        ("contract", "Договір"),
        ("other", "Інше"),
    ]

    STATUS_CHOICES = [
        ("new", "Нова"),
        ("in_progress", "В роботі"),
        ("waiting_documents", "Очікуються документи"),
        ("ready", "Готово"),
        ("issued", "Видано клієнту"),
        ("completed", "Завершено"),
        ("cancelled", "Скасовано"),
    ]

    service_number = models.PositiveIntegerField(
        unique=True,
        blank=True,
        null=True,
        verbose_name="Номер послуги"
    )

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="legal_services",
        verbose_name="Клієнт"
    )

    intake = models.ForeignKey(
        Intake,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="legal_services",
        verbose_name="Звернення"
    )

    service_type = models.CharField(
        max_length=50,
        choices=SERVICE_TYPE_CHOICES,
        default="claim",
        verbose_name="Тип послуги"
    )

    title = models.CharField(
        max_length=255,
        verbose_name="Назва послуги"
    )

    description = models.TextField(
        blank=True,
        verbose_name="Суть послуги"
    )

    deadline = models.DateField(
        null=True,
        blank=True,
        verbose_name="Термін виконання"
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Вартість"
    )

    is_paid = models.BooleanField(
        default=False,
        verbose_name="Оплачено"
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="new",
        verbose_name="Статус"
    )

    folder_path = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="Папка послуги"
    )

    note = models.TextField(
        blank=True,
        verbose_name="Примітка"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-service_number"]
        verbose_name = "Разова послуга"
        verbose_name_plural = "Разові послуги"

    def save(self, *args, **kwargs):
        if self.service_number is None:
            last_service = LegalService.objects.order_by("-service_number").first()

            if last_service and last_service.service_number:
                self.service_number = last_service.service_number + 1
            else:
                self.service_number = 1

        super().save(*args, **kwargs)

        if not self.folder_path:
            client_full_name = f"{self.client.last_name} {self.client.first_name} {self.client.middle_name}".strip()
            folder_name = f"П-{self.service_number:04d}_{client_full_name}"

            service_folder = settings.SLS_SERVICES_ROOT / folder_name

            subfolders = [
                "Анкета",
                "Надані документи",
                "Складений документ",
            ]

            service_folder.mkdir(parents=True, exist_ok=True)

            for subfolder in subfolders:
                (service_folder / subfolder).mkdir(exist_ok=True)

            self.folder_path = str(service_folder)
            super().save(update_fields=["folder_path"])

    def __str__(self):
        return f"П-{self.service_number:04d} - {self.client}"