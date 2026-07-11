from __future__ import annotations

import uuid

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class FileAsset(models.Model):
    """Logical SLS file independent from its physical versions."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True)
    object_id = models.PositiveBigIntegerField(null=True, blank=True)
    content_object = GenericForeignKey("content_type", "object_id")
    field_name = models.CharField(max_length=80, blank=True, default="file")

    title = models.CharField(max_length=500)
    original_name = models.CharField(max_length=500, blank=True)
    current_path = models.CharField(max_length=1400, db_index=True)
    extension = models.CharField(max_length=30, blank=True)
    mime_type = models.CharField(max_length=200, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    sha256 = models.CharField(max_length=64, blank=True, db_index=True)
    category = models.CharField(max_length=120, blank=True)
    source_label = models.CharField(max_length=500, blank=True)
    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_file_assets",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["content_type", "object_id", "field_name"],
                name="sls_file_asset_unique_object_field",
                condition=models.Q(content_type__isnull=False, object_id__isnull=False),
            )
        ]
        verbose_name = "Файл SLS"
        verbose_name_plural = "Файли SLS"

    def __str__(self):
        return self.title or self.original_name or str(self.id)

    @property
    def current_version(self):
        return self.versions.filter(is_current=True).first() or self.versions.first()


class FileVersion(models.Model):
    asset = models.ForeignKey(FileAsset, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    stored_path = models.CharField(max_length=1400)
    source_path = models.CharField(max_length=1400, blank=True)
    original_name = models.CharField(max_length=500, blank=True)
    extension = models.CharField(max_length=30, blank=True)
    mime_type = models.CharField(max_length=200, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    sha256 = models.CharField(max_length=64, db_index=True)
    reason = models.CharField(max_length=300, blank=True)
    is_current = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_file_versions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(fields=["asset", "version_number"], name="sls_file_version_unique_number")
        ]
        verbose_name = "Версія файла"
        verbose_name_plural = "Версії файлів"

    def __str__(self):
        return f"{self.asset} · v{self.version_number}"


class FileAuditEvent(models.Model):
    ACTION_CHOICES = [
        ("create", "Створено"),
        ("version", "Нова версія"),
        ("view", "Переглянуто"),
        ("download", "Завантажено"),
        ("print", "Відкрито для друку"),
        ("restore", "Відновлено версію"),
        ("error", "Помилка"),
    ]

    asset = models.ForeignKey(FileAsset, on_delete=models.CASCADE, related_name="audit_events")
    version = models.ForeignKey(FileVersion, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    details = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Подія файла"
        verbose_name_plural = "Журнал файлів"

    def __str__(self):
        return f"{self.asset} · {self.get_action_display()}"
