from django.contrib import admin
from services.admin_search import UniversalSearchAdminMixin
from .models import Hearing


@admin.register(Hearing)
class HearingAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    list_display = (
        "case",
        "hearing_date",
        "hearing_time",
        "court_name",
        "judge_name",
        "courtroom",
        "result",
        "next_hearing",
    )

    search_fields = (
        "case__case_number",
        "case__case_sequence",
        "case__court_case_number",
        "case__subject",
        "court_name",
        "judge_name",
        "note",
    )

    list_filter = (
        "result",
        "hearing_date",
    )

    fields = (
        "case",
        "hearing_date",
        "hearing_time",
        "court_name",
        "judge_name",
        "courtroom",
        "result",
        "next_hearing",
        "note",
    )
