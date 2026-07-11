import os
import posixpath
import re
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models

from cases.models import Case


case_documents_storage = FileSystemStorage(
    location=settings.SLS_ROOT,
    base_url="/sls-files/"
)


def clean_filename(filename):
    path = Path(filename)
    suffix = path.suffix.lower()

    name = path.stem
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    name = re.sub(r"\s+", "_", name)
    name = name[:60]

    return f"{name}{suffix}"


def relative_to_sls_root(folder_path):
    try:
        root = Path(settings.SLS_ROOT).resolve()
        folder = Path(folder_path).resolve()
        relative = folder.relative_to(root)
        return posixpath.join(*relative.parts)
    except Exception:
        return ""


DOCUMENT_FOLDER_MAP = {
    "zaiava": "02_Заява",
    "zaiava_perehliad_zaochnoho": "02_Заява",
    "zaiava_skasuvannia_nakazu": "02_Заява",
    "pozov": "03_Позов",
    "vidzyv": "04_Відзив",
    "vidpovid_vidzyv": "04_Відзив",
    "zaperechennia": "04_Відзив",
    "poiasnennia": "04_Відзив",
    "dodatkovi_poiasnennia": "04_Відзив",
    "dokaz": "05_Докази",
    "klopotannia": "06_Клопотання",
    "rishennia": "07_Судові рішення",
    "uhvala": "07_Судові рішення",
    "vykonavchyi": "08_Виконавче провадження",
    "adv_zapyt": "09_Листування",
    "vidpovid_zapyt": "09_Листування",
    "lyst": "09_Листування",
    "skarga": "10_Інше",
    "dogovir": "10_Інше",
    "inshe": "10_Інше",
    "apeliatsiina_skarga": "11_Апеляція",
    "kasatsiina_skarga": "12_Касація",
}


def document_target_folder(document_type):
    return DOCUMENT_FOLDER_MAP.get(document_type, "10_Інше")


def case_document_upload_path(instance, filename):
    filename = clean_filename(filename)
    target_folder = document_target_folder(instance.document_type)

    if instance.case and instance.case.folder_path:
        relative_folder = relative_to_sls_root(instance.case.folder_path)

        if relative_folder:
            return posixpath.join(
                relative_folder,
                target_folder,
                filename
            )

    return posixpath.join(
        "Судові справи",
        target_folder,
        filename
    )


class Document(models.Model):
    DOCUMENT_TYPE_CHOICES = [
        ("zaiava", "Заява"),
        ("zaiava_perehliad_zaochnoho", "Заява про перегляд заочного рішення"),
        ("zaiava_skasuvannia_nakazu", "Заява про скасування судового наказу"),
        ("pozov", "Позовна заява"),
        ("vidzyv", "Відзив"),
        ("vidpovid_vidzyv", "Відповідь на відзив"),
        ("zaperechennia", "Заперечення"),
        ("poiasnennia", "Пояснення"),
        ("dodatkovi_poiasnennia", "Додаткові пояснення"),
        ("klopotannia", "Клопотання"),
        ("dokaz", "Доказ"),
        ("rishennia", "Судове рішення"),
        ("uhvala", "Ухвала суду"),
        ("vykonavchyi", "Виконавчий документ"),
        ("adv_zapyt", "Адвокатський запит"),
        ("vidpovid_zapyt", "Відповідь на адвокатський запит"),
        ("lyst", "Лист"),
        ("skarga", "Скарга"),
        ("apeliatsiina_skarga", "Апеляційна скарга"),
        ("kasatsiina_skarga", "Касаційна скарга"),
        ("dogovir", "Договір"),
        ("inshe", "Інше"),
    ]

    case = models.ForeignKey(
        Case,
        on_delete=models.CASCADE,
        related_name="documents",
        verbose_name="Судова справа"
    )

    document_type = models.CharField(
        max_length=50,
        choices=DOCUMENT_TYPE_CHOICES,
        verbose_name="Тип документа"
    )

    title = models.CharField(
        max_length=300,
        verbose_name="Назва документа"
    )

    document_number = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Номер документа / вихідний номер"
    )

    document_date = models.DateField(
        blank=True,
        null=True,
        verbose_name="Дата документа"
    )

    author = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Ким складений / від кого"
    )

    file = models.FileField(
        storage=case_documents_storage,
        upload_to=case_document_upload_path,
        max_length=1000,
        blank=True,
        null=True,
        verbose_name="Файл"
    )

    note = models.TextField(
        blank=True,
        verbose_name="Примітка"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-document_date", "-created_at"]
        verbose_name = "Документ судової справи"
        verbose_name_plural = "Документи судової справи"

    def target_folder_name(self):
        return document_target_folder(self.document_type)

    def file_folder_path(self):
        if not self.file:
            return ""

        try:
            return os.path.dirname(self.file.path)
        except Exception:
            return ""

    def __str__(self):
        return self.title