# Generated manually for SLS AI Core Enterprise Foundation 1.0
import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AIProviderProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.SlugField(max_length=64, unique=True)),
                ("title", models.CharField(max_length=160)),
                ("provider_type", models.CharField(default="mock", max_length=64)),
                ("model_name", models.CharField(blank=True, max_length=160)),
                ("enabled", models.BooleanField(default=True)),
                ("is_default", models.BooleanField(default=False)),
                ("settings_json", models.JSONField(blank=True, default=dict)),
                ("notes", models.TextField(blank=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ("-is_default", "title")},
        ),
        migrations.CreateModel(
            name="AIRequest",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("feature_code", models.CharField(db_index=True, max_length=120)),
                ("instruction_code", models.CharField(blank=True, max_length=120)),
                ("instruction_version", models.CharField(blank=True, max_length=40)),
                ("provider_code", models.CharField(default="mock", max_length=64)),
                ("model_name", models.CharField(blank=True, max_length=160)),
                ("status", models.CharField(choices=[("pending","Очікує"),("running","Виконується"),("succeeded","Успішно"),("failed","Помилка"),("cancelled","Скасовано")], db_index=True, default="pending", max_length=24)),
                ("context_scope", models.CharField(default="none", max_length=40)),
                ("context_objects", models.JSONField(blank=True, default=list)),
                ("input_payload", models.JSONField(blank=True, default=dict)),
                ("input_hash", models.CharField(blank=True, db_index=True, max_length=64)),
                ("output_payload", models.JSONField(blank=True, default=dict)),
                ("error_code", models.CharField(blank=True, max_length=120)),
                ("error_message", models.TextField(blank=True)),
                ("usage_input_units", models.PositiveIntegerField(default=0)),
                ("usage_output_units", models.PositiveIntegerField(default=0)),
                ("usage_total_units", models.PositiveIntegerField(default=0)),
                ("estimated_cost", models.DecimalField(decimal_places=6, default=0, max_digits=14)),
                ("requires_approval", models.BooleanField(default=False)),
                ("contains_personal_data", models.BooleanField(default=False)),
                ("external_transfer_confirmed", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="sls_ai_requests", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("-created_at",), "permissions": [("use_ai_core", "Can use SLS AI Core")]},
        ),
        migrations.CreateModel(
            name="AIWorkspaceSession",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(default="Нова AI-сесія", max_length=240)),
                ("context_scope", models.CharField(default="none", max_length=40)),
                ("context_objects", models.JSONField(blank=True, default=list)),
                ("is_archived", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sls_ai_sessions", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("-updated_at",)},
        ),
        migrations.CreateModel(
            name="AIWorkspaceMessage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("role", models.CharField(choices=[("user","Користувач"),("assistant","AI"),("system","Система")], max_length=20)),
                ("content", models.TextField()),
                ("structured_payload", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("request", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to="sls_ai_core.airequest")),
                ("session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="messages", to="sls_ai_core.aiworkspacesession")),
            ],
            options={"ordering": ("created_at",)},
        ),
        migrations.CreateModel(
            name="AIActionProposal",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("tool_code", models.CharField(max_length=120)),
                ("title", models.CharField(max_length=240)),
                ("description", models.TextField(blank=True)),
                ("payload", models.JSONField(blank=True, default=dict)),
                ("preview_payload", models.JSONField(blank=True, default=dict)),
                ("status", models.CharField(choices=[("proposed","Запропоновано"),("approved","Підтверджено"),("rejected","Відхилено"),("executed","Виконано"),("failed","Помилка")], db_index=True, default="proposed", max_length=24)),
                ("approved_at", models.DateTimeField(blank=True, null=True)),
                ("executed_at", models.DateTimeField(blank=True, null=True)),
                ("execution_result", models.JSONField(blank=True, default=dict)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("approved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="approved_sls_ai_actions", to=settings.AUTH_USER_MODEL)),
                ("request", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="action_proposals", to="sls_ai_core.airequest")),
            ],
            options={"ordering": ("-created_at",)},
        ),
        migrations.AddIndex(
            model_name="airequest",
            index=models.Index(fields=["feature_code", "created_at"], name="sls_ai_core_feature_1a8220_idx"),
        ),
        migrations.AddIndex(
            model_name="airequest",
            index=models.Index(fields=["status", "created_at"], name="sls_ai_core_status_3c9189_idx"),
        ),
    ]
