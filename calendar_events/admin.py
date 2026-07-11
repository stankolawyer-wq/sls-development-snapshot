from django.contrib import admin
from services.admin_search import UniversalSearchAdminMixin
from django.utils.html import format_html

from .models import CalendarEvent


@admin.register(CalendarEvent)
class CalendarEventAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    list_display = (
        "event_date",
        "event_time",
        "event_title_display",
        "reference_display",
        "client_display",
        "subject_display",
        "court_name_display_admin",
        "priority",
        "status",
        "open_source_button",
    )

    list_filter = (
        "event_type",
        "priority",
        "status",
        "event_date",
    )

    search_fields = (
        "title",
        "description",
        "client__last_name",
        "client__first_name",
        "client__middle_name",
        "client__company_name",
        "client__company_edrpou",
        "case__case_number",
        "case__court_case_number",
        "case__subject",
        "case__court_name",
    )

    readonly_fields = (
        "source_app",
        "source_id",
        "reference_display",
        "open_source_button",
    )

    fieldsets = (
        ("Основне", {
            "fields": (
                "title",
                "event_type",
                "event_date",
                "event_time",
                "client",
                "case",
                "description",
                "priority",
                "status",
                "reference_display",
                "open_source_button",
            )
        }),
        ("Нагадування", {
            "fields": (
                "remind_7_days",
                "remind_3_days",
                "remind_1_day",
                "remind_today",
                "remind_1_hour",
            )
        }),
        ("Статус надсилання", {
            "fields": (
                "sent_7_days",
                "sent_3_days",
                "sent_1_day",
                "sent_today",
                "sent_1_hour",
            )
        }),
        ("Джерело", {
            "fields": (
                "source_app",
                "source_id",
            )
        }),
    )

    def event_title_display(self, obj):
        return obj.get_event_type_display() if obj.event_type in ["hearing", "task", "consultation", "service"] else obj.title
    event_title_display.short_description = "Подія"

    def reference_display(self, obj):
        return obj.event_reference()
    reference_display.short_description = "№ / джерело"

    def client_display(self, obj):
        return obj.party_name()
    client_display.short_description = "Клієнт / особа"

    def subject_display(self, obj):
        if obj.case:
            return obj.case.subject or "-"
        return "-"
    subject_display.short_description = "Предмет справи"

    def court_name_display_admin(self, obj):
        return obj.court_name_display()
    court_name_display_admin.short_description = "Суд"

    def open_source_button(self, obj):
        url = obj.admin_change_url() if obj else ""
        if not url:
            return "-"
        return format_html('<a class="button" href="{}">Відкрити</a>', url)
    open_source_button.short_description = "Джерело"
