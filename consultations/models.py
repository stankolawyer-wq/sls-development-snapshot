from django.db import models
from clients.models import Client


class Consultation(models.Model):
    CONSULTATION_TYPE_CHOICES = [
        ("oral", "Усна консультація"),
        ("documents", "Консультація з вивченням документів"),
        ("pro_bono", "Pro bono"),
    ]

    
    RESULT_CHOICES = [
        ("completed", "Завершено"),
        ("contract", "Укладено договір"),
        ("documents_needed", "Потрібно вивчити документи"),
        ("refused", "Відмова"),
    ]

    consultation_number = models.PositiveIntegerField(
        unique=True,
        blank=True,
        null=True,
        verbose_name="Номер консультації"
    )

    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Клієнт"
    )

    without_contract_client = models.BooleanField(
        default=False,
        verbose_name="Клієнт без укладення договору"
    )

    last_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Прізвище"
    )

    first_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Ім'я"
    )

    middle_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="По батькові"
    )

    birth_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата народження"
    )

    phone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="Телефон"
    )

    region = models.CharField(max_length=100, blank=True, verbose_name="Область")
    district = models.CharField(max_length=100, blank=True, verbose_name="Район")
    city = models.CharField(max_length=100, blank=True, verbose_name="Населений пункт")
    street = models.CharField(max_length=150, blank=True, verbose_name="Вулиця")
    house = models.CharField(max_length=30, blank=True, verbose_name="Будинок")
    apartment = models.CharField(max_length=30, blank=True, verbose_name="Квартира")
    zip_code = models.CharField(max_length=20, blank=True, verbose_name="Індекс")

    date = models.DateField(
        verbose_name="Дата консультації"
    )

    source = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Джерело звернення"
    )

    consultation_type = models.CharField(
        max_length=30,
        choices=CONSULTATION_TYPE_CHOICES,
        default="oral",
        verbose_name="Тип консультації"
    )

    question_summary = models.TextField(
        verbose_name="Суть питання"
    )

    document_review = models.BooleanField(
        default=False,
        verbose_name="Вивчення документів"
    )

    deadline = models.DateField(
        null=True,
        blank=True,
        verbose_name="Термін виконання"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1000,
        verbose_name="Сума"
    )

    is_paid = models.BooleanField(
        default=False,
        verbose_name="Оплачено"
    )

    result = models.CharField(
        max_length=30,
        choices=RESULT_CHOICES,
        default="completed",
        verbose_name="Результат"
    )

    note = models.TextField(
        blank=True,
        verbose_name="Примітка"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.consultation_number is None:
            last_consultation = Consultation.objects.order_by("-consultation_number").first()

            if last_consultation and last_consultation.consultation_number:
                self.consultation_number = last_consultation.consultation_number + 1
            else:
                self.consultation_number = 225

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Консультація №{self.consultation_number:04d}"
    

class ConsultationDocument(models.Model):
    consultation = models.ForeignKey(
        Consultation,
        on_delete=models.CASCADE,
        related_name="documents",
        verbose_name="Консультація"
    )

    title = models.CharField(
        max_length=255,
        verbose_name="Назва документа"
    )

    file = models.FileField(
        upload_to="consultations/",
        verbose_name="Файл"
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Документ консультації"
        verbose_name_plural = "Документи консультації"

    def __str__(self):
        return self.title