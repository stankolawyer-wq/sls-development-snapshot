from django.contrib import admin
from services.admin_search import UniversalSearchAdminMixin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    autocomplete_fields = ("client", "case", "intake")

    list_display = (
        "payment_date",
        "party_display",
        "object_display",
        "amount",
        "payment_type",
        "status",
        "income_display",
    )

    list_filter = (
        "payment_type",
        "status",
        "payment_date",
    )

    search_fields = (
        "note",
        "client__client_number",
        "client__last_name",
        "client__first_name",
        "client__middle_name",
        "client__company_name",
        "client__company_edrpou",
        "case__court_case_number",
        "case__subject",
        "intake__intake_number",
        "intake__consultation_number",
        "intake__service_number",
        "intake__title",
        "intake__last_name",
        "intake__first_name",
        "intake__middle_name",
        "intake__company_name",
    )

    readonly_fields = ("source_app", "source_id")

    fields = (
        "client",
        "case",
        "intake",
        "payment_date",
        "amount",
        "payment_type",
        "status",
        "note",
        "source_app",
        "source_id",
    )

    def party_display(self, obj):
        return obj.related_party_name()
    party_display.short_description = "Клієнт / особа"

    def object_display(self, obj):
        return obj.related_object_label()
    object_display.short_description = "Об'єкт"

    def income_display(self, obj):
        return "Ні" if obj.payment_type == "court_fee" else "Так"
    income_display.short_description = "Доходи бюро"
