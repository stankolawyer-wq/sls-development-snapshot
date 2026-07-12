from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class AIProviderProfile(models.Model):
    """Non-secret provider configuration.

    Secrets are never stored here. Real providers read credentials from
    environment variables or an external secret manager.
    """

    code = models.SlugField(max_length=64, unique=True)
    title = models.CharField(max_length=160)
    provider_type = models.CharField(max_length=64, default="mock")
    model_name = models.CharField(max_length=160, blank=True)
    enabled = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    settings_json = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-is_default", "title")
        verbose_name = "AI provider profile"
        verbose_name_plural = "AI provider profiles"

    def __str__(self) -> str:
        return self.title


class AIRequest(models.Model):
    STATUS_PENDING = "pending"
    STATUS_RUNNING = "running"
    STATUS_SUCCEEDED = "succeeded"
    STATUS_FAILED = "failed"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Очікує"),
        (STATUS_RUNNING, "Виконується"),
        (STATUS_SUCCEEDED, "Успішно"),
        (STATUS_FAILED, "Помилка"),
        (STATUS_CANCELLED, "Скасовано"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sls_ai_requests",
    )
    feature_code = models.CharField(max_length=120, db_index=True)
    instruction_code = models.CharField(max_length=120, blank=True)
    instruction_version = models.CharField(max_length=40, blank=True)
    provider_code = models.CharField(max_length=64, default="mock")
    model_name = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)

    context_scope = models.CharField(max_length=40, default="none")
    context_objects = models.JSONField(default=list, blank=True)
    input_payload = models.JSONField(default=dict, blank=True)
    input_hash = models.CharField(max_length=64, blank=True, db_index=True)
    output_payload = models.JSONField(default=dict, blank=True)
    error_code = models.CharField(max_length=120, blank=True)
    error_message = models.TextField(blank=True)

    usage_input_units = models.PositiveIntegerField(default=0)
    usage_output_units = models.PositiveIntegerField(default=0)
    usage_total_units = models.PositiveIntegerField(default=0)
    estimated_cost = models.DecimalField(max_digits=14, decimal_places=6, default=0)

    requires_approval = models.BooleanField(default=False)
    contains_personal_data = models.BooleanField(default=False)
    external_transfer_confirmed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("feature_code", "created_at")),
            models.Index(fields=("status", "created_at")),
        ]
        verbose_name = "AI request"
        verbose_name_plural = "AI requests"
        permissions = [("use_ai_core", "Can use SLS AI Core")]

    def __str__(self) -> str:
        return f"{self.feature_code} · {self.status} · {self.created_at:%d.%m.%Y %H:%M}"

    def mark_running(self) -> None:
        self.status = self.STATUS_RUNNING
        self.started_at = timezone.now()
        self.save(update_fields=("status", "started_at"))

    def mark_succeeded(self, output: dict, *, usage: dict | None = None) -> None:
        usage = usage or {}
        self.status = self.STATUS_SUCCEEDED
        self.output_payload = output
        self.usage_input_units = int(usage.get("input_units") or 0)
        self.usage_output_units = int(usage.get("output_units") or 0)
        self.usage_total_units = int(
            usage.get("total_units")
            or self.usage_input_units + self.usage_output_units
        )
        self.completed_at = timezone.now()
        self.save(update_fields=(
            "status", "output_payload", "usage_input_units",
            "usage_output_units", "usage_total_units", "completed_at",
        ))

    def mark_failed(self, code: str, message: str) -> None:
        self.status = self.STATUS_FAILED
        self.error_code = code[:120]
        self.error_message = message
        self.completed_at = timezone.now()
        self.save(update_fields=("status", "error_code", "error_message", "completed_at"))


class AIActionProposal(models.Model):
    STATUS_PROPOSED = "proposed"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_EXECUTED = "executed"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_PROPOSED, "Запропоновано"),
        (STATUS_APPROVED, "Підтверджено"),
        (STATUS_REJECTED, "Відхилено"),
        (STATUS_EXECUTED, "Виконано"),
        (STATUS_FAILED, "Помилка"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(AIRequest, on_delete=models.CASCADE, null=True, blank=True, related_name="action_proposals")
    legal_analysis = models.ForeignKey(
        "AILegalAnalysis",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="action_proposals",
    )
    tool_code = models.CharField(max_length=120)
    title = models.CharField(max_length=240)
    description = models.TextField(blank=True)
    payload = models.JSONField(default=dict, blank=True)
    preview_payload = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_PROPOSED, db_index=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_sls_ai_actions",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    executed_at = models.DateTimeField(null=True, blank=True)
    execution_result = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "AI action proposal"
        verbose_name_plural = "AI action proposals"

    def __str__(self) -> str:
        return self.title


class AIWorkspaceSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sls_ai_sessions",
    )
    title = models.CharField(max_length=240, default="Нова AI-сесія")
    context_scope = models.CharField(max_length=40, default="none")
    context_objects = models.JSONField(default=list, blank=True)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)
        verbose_name = "AI workspace session"
        verbose_name_plural = "AI workspace sessions"

    def __str__(self) -> str:
        return self.title


class AIWorkspaceMessage(models.Model):
    ROLE_USER = "user"
    ROLE_ASSISTANT = "assistant"
    ROLE_SYSTEM = "system"
    ROLE_CHOICES = [
        (ROLE_USER, "Користувач"),
        (ROLE_ASSISTANT, "AI"),
        (ROLE_SYSTEM, "Система"),
    ]

    session = models.ForeignKey(AIWorkspaceSession, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    structured_payload = models.JSONField(default=dict, blank=True)
    request = models.ForeignKey(AIRequest, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)
        verbose_name = "AI workspace message"
        verbose_name_plural = "AI workspace messages"

    def __str__(self) -> str:
        return f"{self.role}: {self.content[:60]}"


class AIDocumentAnalysis(models.Model):
    STATUS_CHOICES=[('uploaded','Завантажено'),('analyzing','Аналіз'),('review','Перевірка'),('ready','Готово'),('failed','Помилка')]
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False);user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='sls_ai_document_analyses');original_filename=models.CharField(max_length=255);source_file=models.FileField(upload_to='sls_ai/document_intelligence/source/%Y/%m/');source_sha256=models.CharField(max_length=64,blank=True,db_index=True);status=models.CharField(max_length=24,choices=STATUS_CHOICES,default='uploaded',db_index=True);provider_code=models.CharField(max_length=64,default='mock');model_name=models.CharField(max_length=160,blank=True);analysis_json=models.JSONField(default=dict,blank=True);quality_json=models.JSONField(default=dict,blank=True);error_message=models.TextField(blank=True);created_at=models.DateTimeField(auto_now_add=True);updated_at=models.DateTimeField(auto_now=True)
    class Meta:ordering=('-created_at',)
    def __str__(self):return self.original_filename
class AIDocumentScenarioDraft(models.Model):
    STATUS_CHOICES=[('draft','Чернетка'),('reviewed','Перевірено'),('saved','Збережено'),('failed','Помилка')]
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False);analysis=models.OneToOneField(AIDocumentAnalysis,on_delete=models.CASCADE,related_name='scenario_draft');scenario_code=models.SlugField(max_length=160);title=models.CharField(max_length=255);category=models.CharField(max_length=160,blank=True);scenario_json=models.JSONField(default=dict);smart_form_json=models.JSONField(default=list);quality_json=models.JSONField(default=dict);marked_template=models.FileField(upload_to='sls_ai/document_intelligence/marked/%Y/%m/',blank=True);status=models.CharField(max_length=24,choices=STATUS_CHOICES,default='draft',db_index=True);canonical_scenario_path=models.CharField(max_length=500,blank=True);created_at=models.DateTimeField(auto_now_add=True);updated_at=models.DateTimeField(auto_now=True)
    class Meta:ordering=('-created_at',)
    def __str__(self):return self.title



class AIKnowledgeChunk(models.Model):
    SOURCE_INTERNAL = "internal"
    SOURCE_LEGISLATION = "legislation"
    SOURCE_CASE_LAW = "case_law"
    SOURCE_TEMPLATE = "template"
    SOURCE_CHOICES = [
        (SOURCE_INTERNAL, "Внутрішня база"),
        (SOURCE_LEGISLATION, "Законодавство"),
        (SOURCE_CASE_LAW, "Судова практика"),
        (SOURCE_TEMPLATE, "Шаблон/формулювання"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    content = models.TextField()
    source_type = models.CharField(max_length=30, choices=SOURCE_CHOICES)
    source_reference = models.CharField(max_length=500, blank=True)
    effective_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    metadata_json = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sls_ai_knowledge_chunks",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("source_type", "title")
        verbose_name = "AI knowledge chunk"
        verbose_name_plural = "AI knowledge chunks"

    def __str__(self):
        return self.title


class AILegalAnalysis(models.Model):
    TYPE_CASE = "case"
    TYPE_EVIDENCE = "evidence"
    TYPE_CHOICES = [
        (TYPE_CASE, "Аналіз справи"),
        (TYPE_EVIDENCE, "Матриця доказів"),
    ]
    STATUS_RUNNING = "running"
    STATUS_READY = "ready"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_RUNNING, "Виконується"),
        (STATUS_READY, "Готово"),
        (STATUS_FAILED, "Помилка"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sls_ai_legal_analyses",
    )
    case_object_id = models.CharField(max_length=100, db_index=True)
    analysis_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    provider_code = models.CharField(max_length=64, default="mock")
    model_name = models.CharField(max_length=160, blank=True)
    status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default=STATUS_RUNNING,
        db_index=True,
    )
    context_json = models.JSONField(default=dict, blank=True)
    knowledge_json = models.JSONField(default=list, blank=True)
    result_json = models.JSONField(default=dict, blank=True)
    usage_json = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "AI legal analysis"
        verbose_name_plural = "AI legal analyses"

    def __str__(self):
        return f"{self.get_analysis_type_display()} · {self.case_object_id}"
