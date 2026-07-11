# Generated for SLS Sprint 5.3 Universal File Platform.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("contenttypes", "0002_remove_content_type_name"),
    ]
    operations = [
        migrations.CreateModel(
            name="FileAsset",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("object_id", models.PositiveBigIntegerField(blank=True, null=True)),
                ("field_name", models.CharField(blank=True, default="file", max_length=80)),
                ("title", models.CharField(max_length=500)),
                ("original_name", models.CharField(blank=True, max_length=500)),
                ("current_path", models.CharField(db_index=True, max_length=1400)),
                ("extension", models.CharField(blank=True, max_length=30)),
                ("mime_type", models.CharField(blank=True, max_length=200)),
                ("size", models.PositiveBigIntegerField(default=0)),
                ("sha256", models.CharField(blank=True, db_index=True, max_length=64)),
                ("category", models.CharField(blank=True, max_length=120)),
                ("source_label", models.CharField(blank=True, max_length=500)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("content_type", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to="contenttypes.contenttype")),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="created_file_assets", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "Файл SLS", "verbose_name_plural": "Файли SLS", "ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="FileVersion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("version_number", models.PositiveIntegerField()),
                ("stored_path", models.CharField(max_length=1400)),
                ("source_path", models.CharField(blank=True, max_length=1400)),
                ("original_name", models.CharField(blank=True, max_length=500)),
                ("extension", models.CharField(blank=True, max_length=30)),
                ("mime_type", models.CharField(blank=True, max_length=200)),
                ("size", models.PositiveBigIntegerField(default=0)),
                ("sha256", models.CharField(db_index=True, max_length=64)),
                ("reason", models.CharField(blank=True, max_length=300)),
                ("is_current", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("asset", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="versions", to="sls_file_platform.fileasset")),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="created_file_versions", to=settings.AUTH_USER_MODEL)),
            ],
            options={"verbose_name": "Версія файла", "verbose_name_plural": "Версії файлів", "ordering": ["-version_number"]},
        ),
        migrations.CreateModel(
            name="FileAuditEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(choices=[("create", "Створено"), ("version", "Нова версія"), ("view", "Переглянуто"), ("download", "Завантажено"), ("print", "Відкрито для друку"), ("restore", "Відновлено версію"), ("error", "Помилка")], max_length=30)),
                ("details", models.JSONField(blank=True, default=dict)),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("asset", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="audit_events", to="sls_file_platform.fileasset")),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ("version", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to="sls_file_platform.fileversion")),
            ],
            options={"verbose_name": "Подія файла", "verbose_name_plural": "Журнал файлів", "ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="fileasset",
            constraint=models.UniqueConstraint(condition=models.Q(content_type__isnull=False, object_id__isnull=False), fields=("content_type", "object_id", "field_name"), name="sls_file_asset_unique_object_field"),
        ),
        migrations.AddConstraint(
            model_name="fileversion",
            constraint=models.UniqueConstraint(fields=("asset", "version_number"), name="sls_file_version_unique_number"),
        ),
    ]
