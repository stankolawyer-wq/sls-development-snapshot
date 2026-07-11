from django.db import models


class NotificationLog(models.Model):
    STATUS_CHOICES = [
        ("pending", "Очікує"),
        ("sent", "Відправлено"),
        ("failed", "Помилка"),
        ("skipped", "Пропущено"),
    ]

    CHANNEL_CHOICES = [
        ("telegram", "Telegram"),
        ("email", "Email"),
        ("system", "Система"),
    ]

    title = models.CharField(
        max_length=255,
        verbose_name="Назва"
    )

    message = models.TextField(
        verbose_name="Текст повідомлення"
    )

    channel = models.CharField(
        max_length=30,
        choices=CHANNEL_CHOICES,
        default="telegram",
        verbose_name="Канал"
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="pending",
        verbose_name="Статус"
    )

    related_object = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Пов'язаний об'єкт"
    )

    error_message = models.TextField(
        blank=True,
        verbose_name="Текст помилки"
    )

    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Дата відправки"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата створення"
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Журнал повідомлення"
        verbose_name_plural = "Журнал повідомлень"

    def __str__(self):
        return self.title