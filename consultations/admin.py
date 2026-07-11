from django.contrib import admin
from services.admin_search import UniversalSearchAdminMixin
from .models import Consultation, ConsultationDocument


class ConsultationDocumentInline(admin.TabularInline):
    model = ConsultationDocument
    extra = 1


@admin.register(Consultation)
class ConsultationAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    list_display = (
        "consultation_number",
        "date",
        "client",
        "without_contract_client",
        "last_name",
        "first_name",
        "consultation_type",
        "amount",
        "is_paid",
        "result",
        "deadline",
    )

    search_fields = (
        "consultation_number",
        "client__last_name",
        "client__first_name",
        "last_name",
        "first_name",
        "middle_name",
        "phone",
        "question_summary",
    )

    list_filter = (
        "consultation_type",
        "is_paid",
        "result",
        "without_contract_client",
    )

    fieldsets = (
        ("Основні дані", {
            "fields": (
                "consultation_number",
                "client",
                "without_contract_client",
                "date",
            )
        }),

        ("Клієнт без договору", {
            "fields": (
                "last_name",
                "first_name",
                "middle_name",
                "birth_date",
                "phone",
            )
        }),

        ("Місце проживання", {
            "fields": (
                "region",
                "district",
                "city",
                "street",
                "house",
                "apartment",
                "zip_code",
            )
        }),

        ("Деталі консультації", {
            "fields": (
                "source",
                "consultation_type",
                "question_summary",
                "document_review",
                "deadline",
            )
        }),

        ("Фінанси", {
            "fields": (
                "amount",
                "is_paid",
            )
        }),

        ("Результат", {
            "fields": (
                "result",
                "note",
            )
        }),
    )


    inlines = [
        ConsultationDocumentInline,
    ]