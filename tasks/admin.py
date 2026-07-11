from django.contrib import admin
from services.admin_search import UniversalSearchAdminMixin
from django.utils.html import format_html
from django.urls import reverse

from .models import Task


@admin.register(Task)
class TaskAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    autocomplete_fields = ("client", "intake", "case")

    list_display = (
        "title",
        "task_type",
        "related_code_display",
        "related_subject_display",
        "deadline",
        "deadline_time",
        "priority",
        "status",
    )

    list_filter = (
        "task_type",
        "priority",
        "status",
        "deadline",
    )

    search_fields = (
        "title",
        "description",
        "client__client_number",
        "client__last_name",
        "client__first_name",
        "client__middle_name",
        "client__company_name",
        "intake__last_name",
        "intake__first_name",
        "intake__middle_name",
        "intake__company_name",
        "intake__title",
        "case__court_case_number",
        "case__subject",
    )

    readonly_fields = (
        "related_code_display",
        "related_subject_display",
        "created_at",
        "updated_at",
        "completed_at",
    )

    fieldsets = (
        ("Завдання", {
            "fields": (
                "task_type",
                "title",
                "description",
                "deadline",
                "deadline_time",
                "reminder_date",
                "priority",
                "status",
                "lawyer",
            )
        }),
        ("Пов'язано з", {
            "fields": (
                "client",
                "intake",
                "case",
                "related_code_display",
                "related_subject_display",
            )
        }),
        ("Система", {
            "fields": (
                "created_at",
                "updated_at",
                "completed_at",
            )
        }),
    )

    def related_code_display(self, obj):
        return obj.related_code() if obj and obj.pk else "—"
    related_code_display.short_description = "Номер / код"

    def related_subject_display(self, obj):
        return obj.related_subject() if obj and obj.pk else "—"
    related_subject_display.short_description = "Особа / предмет"
