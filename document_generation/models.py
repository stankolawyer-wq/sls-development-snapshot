from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.storage import FileSystemStorage
from django.db import models


document_template_storage = FileSystemStorage(
    location=settings.DOCUMENT_TEMPLATES_ROOT,
    base_url="/document-templates/",
)


class DocumentTemplate(models.Model):
    OBJECT_TYPE_CHOICES = [
        ("case", "Судова справа"),
        ("service", "Разова послуга"),
        ("client", "Досьє клієнта"),
        ("contract", "Договір"),
        ("intake", "Звернення / консультація"),
        ("universal", "Універсальний шаблон"),
    ]

    CATEGORY_CHOICES = [
        ("procedural", "Процесуальні документи"),
        ("applications", "Заяви / клопотання"),
        ("letters", "Листування / запити"),
        ("contracts", "Договори"),
        ("internal", "Внутрішні документи SLS"),
        ("other", "Інше"),
    ]

    name = models.CharField(max_length=255, verbose_name="Назва шаблону")
    code = models.SlugField(max_length=120, unique=True, verbose_name="Код шаблону")
    object_type = models.CharField(
        max_length=30,
        choices=OBJECT_TYPE_CHOICES,
        default="case",
        verbose_name="Тип об'єкта",
    )
    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default="procedural",
        verbose_name="Категорія",
    )
    template_file = models.FileField(
        storage=document_template_storage,
        upload_to="docx/",
        max_length=1000,
        verbose_name="DOCX-шаблон",
        help_text="Шаблон має бути у форматі .docx і може містити змінні docxtpl, наприклад {{ client_full_name }}.",
    )
    output_title_template = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Шаблон назви готового документа",
        help_text="Наприклад: Відзив {{ case_code }} {{ client_full_name }}. Якщо порожньо — використовується назва шаблону.",
    )
    description = models.TextField(blank=True, verbose_name="Опис / призначення")
    variables_help = models.TextField(
        blank=True,
        verbose_name="Підказка щодо змінних",
        help_text="Службове поле для фіксації змінних, які використовує цей шаблон.",
    )
    is_active = models.BooleanField(default=True, verbose_name="Активний")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Створено")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Оновлено")

    class Meta:
        ordering = ["object_type", "category", "name"]
        verbose_name = "Шаблон документа"
        verbose_name_plural = "Document Builder — шаблони"

    def __str__(self):
        return f"{self.name} ({self.get_object_type_display()})"


class GeneratedDocument(models.Model):
    OBJECT_TYPE_CHOICES = DocumentTemplate.OBJECT_TYPE_CHOICES

    template = models.ForeignKey(
        DocumentTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_documents",
        verbose_name="Шаблон",
    )
    object_type = models.CharField(max_length=30, choices=OBJECT_TYPE_CHOICES, verbose_name="Тип об'єкта")
    object_id = models.PositiveIntegerField(verbose_name="ID об'єкта")
    object_label = models.CharField(max_length=500, blank=True, verbose_name="Об'єкт")
    title = models.CharField(max_length=500, verbose_name="Назва документа")
    output_path = models.CharField(max_length=1200, verbose_name="Шлях до файлу")
    created_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Створив",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата створення")
    note = models.TextField(blank=True, verbose_name="Примітка")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Згенерований документ"
        verbose_name_plural = "Document Builder — журнал генерації"

    def __str__(self):
        return self.title



class DocumentScenario(models.Model):
    """SLS Document Builder Scenario Engine.

    Сценарій — це паспорт документа: що запитувати, що підтягувати з SLS,
    як формувати попередній перегляд і куди зберігати результат.
    Додавання нового типу документа має відбуватися через новий сценарій,
    а не через переписування архітектури Document Builder.
    """

    DOCUMENT_TYPE_CHOICES = [
        ("claim", "Позовна заява"),
        ("advocate_request", "Адвокатський запит"),
        ("response", "Відзив"),
        ("application", "Заява / клопотання"),
        ("appeal", "Апеляційна скарга"),
        ("cassation", "Касаційна скарга"),
        ("other", "Інший документ"),
    ]

    SOURCE_TYPE_CHOICES = DocumentTemplate.OBJECT_TYPE_CHOICES

    name = models.CharField(max_length=255, verbose_name="Назва сценарію")
    code = models.SlugField(max_length=140, unique=True, verbose_name="Код сценарію")
    document_type = models.CharField(max_length=40, choices=DOCUMENT_TYPE_CHOICES, default="claim", verbose_name="Тип документа")
    subject = models.CharField(max_length=255, blank=True, verbose_name="Предмет / підвид документа")
    source_type = models.CharField(max_length=30, choices=SOURCE_TYPE_CHOICES, default="case", verbose_name="Базове джерело даних")
    description = models.TextField(blank=True, verbose_name="Опис сценарію")
    field_schema = models.JSONField(default=list, blank=True, verbose_name="Схема полів")
    preview_template = models.TextField(blank=True, verbose_name="HTML-шаблон попереднього перегляду")
    output_title_template = models.CharField(max_length=255, blank=True, verbose_name="Шаблон назви готового документа")
    document_template = models.ForeignKey(
        "document_generation.DocumentTemplate",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scenarios",
        verbose_name="DOCX-шаблон для збереження",
        help_text="Якщо обрано, SLS генерує DOCX на основі цього шаблону і зберігає його форматування. Якщо порожньо — використовується корпоративний renderer сценарію.",
    )
    add_sls_footer = models.BooleanField(
        default=True,
        verbose_name="Додавати нижній SLS-напис",
        help_text="Для адвокатського запиту вимикається, бо там використовується власний фірмовий бланк.",
    )
    is_active = models.BooleanField(default=True, verbose_name="Активний")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Створено")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Оновлено")

    class Meta:
        ordering = ["document_type", "name"]
        verbose_name = "SLS DB — сценарій документа"
        verbose_name_plural = "SLS DB — сценарії документів"

    def __str__(self):
        subject = f" {self.subject}" if self.subject else ""
        return f"{self.get_document_type_display()}{subject}"


class DocumentBuild(models.Model):
    """Журнал запусків сценарного Document Builder."""

    scenario = models.ForeignKey(DocumentScenario, on_delete=models.SET_NULL, null=True, blank=True, related_name="builds", verbose_name="Сценарій")
    object_type = models.CharField(max_length=30, choices=DocumentTemplate.OBJECT_TYPE_CHOICES, verbose_name="Тип джерела")
    object_id = models.PositiveIntegerField(null=True, blank=True, verbose_name="ID джерела")
    object_label = models.CharField(max_length=500, blank=True, verbose_name="Джерело")
    title = models.CharField(max_length=500, verbose_name="Назва документа")
    input_data = models.JSONField(default=dict, blank=True, verbose_name="Дані анкети")
    preview_html = models.TextField(blank=True, verbose_name="HTML попереднього перегляду")
    output_path = models.CharField(max_length=1200, blank=True, verbose_name="Шлях до DOCX")
    created_by = models.ForeignKey(get_user_model(), on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Створив")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата створення")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "SLS DB — згенерований документ"
        verbose_name_plural = "SLS DB — журнал генерації"

    def __str__(self):
        return self.title
