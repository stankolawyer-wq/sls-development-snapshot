from django.contrib import admin
from django.utils.html import format_html

from .models import DocumentBuild, DocumentScenario, DocumentTemplate, GeneratedDocument


@admin.register(DocumentTemplate)
class DocumentTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "object_type", "category", "is_active", "updated_at")
    list_filter = ("object_type", "category", "is_active")
    search_fields = ("name", "code", "description", "variables_help")
    readonly_fields = ("created_at", "updated_at", "available_variables")
    fieldsets = (
        ("Основне", {"fields": ("name", "code", "object_type", "category", "is_active")}),
        ("Файл шаблону", {"fields": ("template_file", "output_title_template")}),
        ("Опис", {"fields": ("description", "variables_help", "available_variables")}),
        ("Система", {"fields": ("created_at", "updated_at")}),
    )

    def available_variables(self, obj=None):
        variables = [
            "{{ bureau_name }}", "{{ lawyer_full_name }}", "{{ lawyer_short_name }}",
            "{{ client_full_name }}", "{{ client_identifier }}", "{{ client_address }}", "{{ client_phone }}", "{{ client_email }}",
            "{{ contract_code }}", "{{ contract_date }}",
            "{{ case_code }}", "{{ court_case_number }}", "{{ case_subject }}", "{{ court_name }}", "{{ judge_name }}",
            "{{ case_category }}", "{{ case_status }}", "{{ case_stage }}", "{{ case_result }}",
            "{{ plaintiff_full_name }}", "{{ plaintiff_birth_date }}", "{{ plaintiff_address }}", "{{ plaintiff_identifier }}", "{{ plaintiff_phone }}", "{{ plaintiff_email }}",
            "{{ defendant_full_name }}", "{{ defendant_birth_date }}", "{{ defendant_address }}", "{{ defendant_identifier }}", "{{ defendant_phone }}", "{{ defendant_email }}",
            "{{ third_party_full_name }}", "{{ third_party_address }}", "{{ third_party_identifier }}",
            "{{ service_code }}", "{{ service_title }}", "{{ service_description }}", "{{ service_status }}",
            "{{ today }}", "{{ today_text }}",
        ]
        return format_html("<code>{}</code>", " &nbsp; ".join(variables))

    available_variables.short_description = "Базові змінні Document Builder"


@admin.register(GeneratedDocument)
class GeneratedDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "object_type", "object_label", "template", "created_by", "created_at", "open_file")
    list_filter = ("object_type", "template", "created_at")
    search_fields = ("title", "object_label", "output_path", "template__name")
    readonly_fields = ("template", "object_type", "object_id", "object_label", "title", "output_path", "created_by", "created_at", "open_file")

    def has_add_permission(self, request):
        return False

    def open_file(self, obj):
        if not obj or not obj.output_path:
            return "—"
        return format_html('<span style="font-family:monospace;">{}</span>', obj.output_path)

    open_file.short_description = "Файл"



@admin.register(DocumentScenario)
class DocumentScenarioAdmin(admin.ModelAdmin):
    list_display = ("name", "document_type", "subject", "source_type", "is_active", "updated_at")
    list_filter = ("document_type", "source_type", "is_active")
    search_fields = ("name", "code", "subject", "description")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Основне", {"fields": ("name", "code", "document_type", "subject", "source_type", "is_active")}),
        ("DOCX і стиль", {"fields": ("document_template", "add_sls_footer", "output_title_template")}),
        ("Сценарій", {"fields": ("description", "field_schema", "preview_template")}),
        ("Система", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(DocumentBuild)
class DocumentBuildAdmin(admin.ModelAdmin):
    list_display = ("title", "scenario", "object_type", "object_label", "created_by", "created_at")
    list_filter = ("scenario", "object_type", "created_at")
    search_fields = ("title", "object_label", "output_path")
    readonly_fields = ("scenario", "object_type", "object_id", "object_label", "title", "input_data", "preview_html", "output_path", "created_by", "created_at")

    def has_add_permission(self, request):
        return False
