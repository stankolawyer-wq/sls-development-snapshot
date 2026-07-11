import os

from django.contrib import admin, messages
from services.admin_search import UniversalSearchAdminMixin
from django.db.models import Q
from django.urls import path, reverse
from django.shortcuts import redirect
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .models import LegalService


def safe_reverse(name, *args):
    try:
        return reverse(name, args=args)
    except Exception:
        return ""


@admin.register(LegalService)
class LegalServiceAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    autocomplete_fields = ("client", "intake")

    list_display = (
        "service_code_display",
        "client_link",
        "service_type",
        "title",
        "deadline",
        "price",
        "paid_display",
        "status",
        "open_folder_button",
    )

    list_filter = (
        "service_type",
        "status",
        "is_paid",
        "deadline",
    )

    search_fields = (
        "title",
        "description",
        "note",
        "client__client_number",
        "client__last_name",
        "client__first_name",
        "client__middle_name",
        "client__phone",
        "client__company_name",
        "client__company_edrpou",
        "intake__intake_number",
        "intake__consultation_number",
        "intake__service_number",
        "intake__title",
        "intake__last_name",
        "intake__first_name",
        "intake__middle_name",
        "intake__phone",
    )

    readonly_fields = (
        "service_number",
        "folder_path",
        "service_code_display",
        "open_folder_button",
        "document_builder_panel",
    )

    list_per_page = 30
    date_hierarchy = "deadline"

    fieldsets = (
        ("Основне", {
            "fields": (
                "service_code_display",
                "service_number",
                "client",
                "intake",
                "service_type",
                "title",
                "description",
            )
        }),
        ("Строки та фінанси", {
            "fields": (
                "deadline",
                "price",
                "is_paid",
                "status",
            )
        }),
        ("Система", {
            "fields": (
                "folder_path",
                "open_folder_button",
                "document_builder_panel",
                "note",
            )
        }),
    )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<int:service_id>/open-folder/",
                self.admin_site.admin_view(self.open_folder_view),
                name="legal-service-open-folder",
            ),
        ]
        return custom_urls + urls

    def get_search_results(self, request, queryset, search_term):
        queryset, may_have_duplicates = super().get_search_results(request, queryset, search_term)
        term = (search_term or "").strip()
        digits = "".join(ch for ch in term if ch.isdigit())

        if digits:
            try:
                number = int(digits)
                queryset = queryset | self.model.objects.filter(
                    Q(service_number=number)
                    | Q(client__client_number=number)
                    | Q(intake__intake_number=number)
                    | Q(intake__consultation_number=number)
                    | Q(intake__service_number=number)
                )
                may_have_duplicates = True
            except ValueError:
                pass

        return queryset, may_have_duplicates

    def service_code_display(self, obj):
        if obj and obj.service_number:
            return f"П-{obj.service_number:04d}"
        return "Буде присвоєно після збереження"
    service_code_display.short_description = "№ послуги"
    service_code_display.admin_order_field = "service_number"

    def client_link(self, obj):
        if not obj or not obj.client_id:
            return "—"
        url = safe_reverse("admin:clients_client_change", obj.client_id)
        label = str(obj.client)
        if url:
            return format_html('<a href="{}" style="font-weight:800;">{}</a>', url, label)
        return label
    client_link.short_description = "Клієнт"
    client_link.admin_order_field = "client"

    def paid_display(self, obj):
        if obj.is_paid:
            return format_html('<span class="sls-status-paid">✅ Оплачено</span>')
        return format_html('<span class="sls-status-unpaid">⏳ Не оплачено</span>')
    paid_display.short_description = "Оплата"
    paid_display.admin_order_field = "is_paid"

    def open_folder_button(self, obj):
        if not obj or not obj.pk:
            return "Збережіть послугу"
        url = safe_reverse("admin:legal-service-open-folder", obj.pk)
        if not url:
            return "—"
        return format_html('<a class="button" href="{}">📂 Відкрити папку</a>', url)
    open_folder_button.short_description = "Папка"


    def document_builder_panel(self, obj):
        if not obj or not obj.pk:
            return "Збережіть послугу"
        sls_studio = f'<a class="button" style="color:#111 !important;font-weight:800;" href="/document-platform/?object_type=service&object_id={obj.pk}">🧠 SLS Document Platform</a>'
        return format_html('<div style="display:flex; flex-direction:column; gap:8px; max-width:340px;">{}</div>', mark_safe(sls_studio))
    document_builder_panel.short_description = "Document Builder"

    def open_folder_view(self, request, service_id):
        service = LegalService.objects.get(pk=service_id)
        if service.folder_path and os.path.exists(service.folder_path):
            os.startfile(service.folder_path)
            self.message_user(request, "Папку послуги відкрито.", messages.SUCCESS)
        else:
            self.message_user(request, "Папка послуги не знайдена.", messages.ERROR)
        return redirect(f"/admin/legal_services/legalservice/{service_id}/change/")
