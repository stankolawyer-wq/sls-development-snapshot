from django.db import models
from clients.models import Client


class FamilyMember(models.Model):
    RELATION_CHOICES = [
        ("wife", "Дружина"),
        ("husband", "Чоловік"),
        ("son", "Син"),
        ("daughter", "Донька"),
        ("father", "Батько"),
        ("mother", "Мати"),
        ("brother", "Брат"),
        ("sister", "Сестра"),
        ("grandfather", "Дід"),
        ("grandmother", "Баба"),
        ("other", "Інше"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="family_members",
        verbose_name="Клієнт"
    )

    relation = models.CharField(
        max_length=20,
        choices=RELATION_CHOICES,
        verbose_name="Ступінь споріднення"
    )

    last_name = models.CharField(
        max_length=100,
        verbose_name="Прізвище"
    )

    first_name = models.CharField(
        max_length=100,
        verbose_name="Ім'я"
    )

    middle_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="По батькові"
    )

    birth_date = models.DateField(
        blank=True,
        null=True,
        verbose_name="Дата народження"
    )

    rnokpp = models.CharField(
        max_length=10,
        blank=True,
        verbose_name="РНОКПП"
    )

    note = models.TextField(
        blank=True,
        verbose_name="Примітка"
    )

    def __str__(self):
        return (
            f"{self.get_relation_display()} - "
            f"{self.last_name} {self.first_name}"
        )