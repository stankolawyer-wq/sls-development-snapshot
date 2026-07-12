import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("sls_ai_core", "0002_document_intelligence"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AIKnowledgeChunk",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=255)),
                ("content", models.TextField()),
                ("source_type", models.CharField(choices=[("internal","Внутрішня база"),("legislation","Законодавство"),("case_law","Судова практика"),("template","Шаблон/формулювання")], max_length=30)),
                ("source_reference", models.CharField(blank=True, max_length=500)),
                ("effective_date", models.DateField(blank=True, null=True)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("metadata_json", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="sls_ai_knowledge_chunks", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("source_type", "title")},
        ),
        migrations.CreateModel(
            name="AILegalAnalysis",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("case_object_id", models.CharField(db_index=True, max_length=100)),
                ("analysis_type", models.CharField(choices=[("case","Аналіз справи"),("evidence","Матриця доказів")], max_length=30)),
                ("provider_code", models.CharField(default="mock", max_length=64)),
                ("model_name", models.CharField(blank=True, max_length=160)),
                ("status", models.CharField(choices=[("running","Виконується"),("ready","Готово"),("failed","Помилка")], db_index=True, default="running", max_length=24)),
                ("context_json", models.JSONField(blank=True, default=dict)),
                ("knowledge_json", models.JSONField(blank=True, default=list)),
                ("result_json", models.JSONField(blank=True, default=dict)),
                ("usage_json", models.JSONField(blank=True, default=dict)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sls_ai_legal_analyses", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("-created_at",)},
        ),
        migrations.AddField(
            model_name="aiactionproposal",
            name="legal_analysis",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="action_proposals", to="sls_ai_core.ailegalanalysis"),
        ),
        migrations.AlterField(
            model_name="aiactionproposal",
            name="request",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="action_proposals", to="sls_ai_core.airequest"),
        ),
    ]
