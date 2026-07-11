from django.db import models
from cases.models import Case


class Hearing(models.Model):
    HEARING_RESULT_CHOICES = [
        ("appointed", "Призначено"),
        ("held", "Відбулося"),
        ("adjourned", "Відкладено"),
        ("break", "Оголошено перерву"),
        ("decision", "Ухвалено рішення"),
    ]

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="hearings",
        verbose_name="Судова справа"
    )

    hearing_date = models.DateField(verbose_name="Дата засідання")
    hearing_time = models.TimeField(blank=True, null=True, verbose_name="Час засідання")
    court_name = models.CharField(max_length=300, blank=True, verbose_name="Найменування суду")
    judge_name = models.CharField(max_length=200, blank=True, verbose_name="Суддя")
    courtroom = models.CharField(max_length=100, blank=True, verbose_name="Зал судових засідань")
    result = models.CharField(max_length=20, choices=HEARING_RESULT_CHOICES, default="appointed", verbose_name="Результат засідання")
    next_hearing = models.DateField(blank=True, null=True, verbose_name="Наступне засідання")
    note = models.TextField(blank=True, verbose_name="Примітка")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["hearing_date", "hearing_time"]
        verbose_name = "Судове засідання"
        verbose_name_plural = "Судові засідання"

    def __str__(self):
        return f"{self.case} - {self.hearing_date}"
