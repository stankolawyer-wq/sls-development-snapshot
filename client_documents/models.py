import posixpath
import re
from pathlib import Path

from django.db import models
from django.conf import settings
from django.core.files.storage import FileSystemStorage

from clients.models import Client


client_documents_storage = FileSystemStorage(
    location=settings.SLS_ROOT,
    base_url="/sls-files/"
)


def clean_filename(filename):
    path = Path(filename)
    suffix = path.suffix.lower()

    name = path.stem
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    name = re.sub(r"\s+", "_", name)
    name = name[:45]

    return f"{name}{suffix}"


def relative_to_sls_root(folder_path):
    try:
        root = Path(settings.SLS_ROOT).resolve()
        folder = Path(folder_path).resolve()
        relative = folder.relative_to(root)
        return posixpath.join(*relative.parts)
    except Exception:
        return ""


def client_document_upload_path(instance, filename):
    filename = clean_filename(filename)
    client = instance.client

    if client and client.folder_path:
        relative_folder = relative_to_sls_root(client.folder_path)

        if relative_folder:
            return posixpath.join(
                relative_folder,
                "Документи клієнта",
                filename
            )

    return posixpath.join(
        "Клієнти",
        "Документи клієнта",
        filename
    )


class ClientDocument(models.Model):
    DOCUMENT_CHOICES = [
        ("passport", "Паспорт"),
        ("id_card", "ID-картка"),
        ("rnokpp", "РНОКПП"),
        ("birth_certificate", "Свідоцтво про народження"),
        ("marriage_certificate", "Свідоцтво про шлюб"),
        ("death_certificate", "Свідоцтво про смерть"),
        ("military", "Військовий квиток"),
        ("military_service", "Документи про військову службу"),
        ("ubd", "Посвідчення УБД"),
        ("vpo", "Довідка ВПО"),
        ("pension_card", "Пенсійне посвідчення"),
        ("pension", "Пенсійні документи"),
        ("medical", "Медичні документи"),
        ("inheritance", "Спадкові документи"),
        ("property", "Документи на нерухоме майно"),
        ("land", "Земельні документи"),
        ("employment", "Трудові документи"),
        ("bank", "Банківські документи"),
        ("power_of_attorney", "Довіреність"),
        ("court", "Судові документи"),
        ("executive", "Документи виконавчого провадження"),
        ("photo", "Фото"),
        ("video", "Відео"),
        ("audio", "Аудіозапис"),
        ("other", "Інший документ"),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="client_documents",
        verbose_name="Досьє клієнта"
    )

    document_type = models.CharField(
        max_length=50,
        choices=DOCUMENT_CHOICES,
        verbose_name="Тип документа"
    )

    title = models.CharField(
        max_length=255,
        verbose_name="Назва документа"
    )

    document_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата документа"
    )

    file = models.FileField(
        storage=client_documents_storage,
        upload_to=client_document_upload_path,
        max_length=1000,
        blank=True,
        null=True,
        verbose_name="Файл"
    )

    note = models.TextField(
        blank=True,
        verbose_name="Примітка"
    )

    is_original = models.BooleanField(
        default=False,
        verbose_name="Оригінал документа"
    )

    received_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата отримання"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Документ досьє"
        verbose_name_plural = "Документи досьє"

    def __str__(self):
        return self.title