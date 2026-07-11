from django.contrib import admin
from django.utils.html import format_html

from services.admin_search import UniversalSearchAdminMixin
from sls_document_viewer.engine import viewer_url
from sls_file_platform.services import asset_for_instance, ensure_asset_for_instance, viewer_url as file_platform_url

from .models import ClientDocument


@admin.register(ClientDocument)
class ClientDocumentAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    list_display = ("client", "document_type", "title", "document_date", "received_date", "is_original", "view_file")
    search_fields = ("title", "client__client_number", "client__client_year", "client__last_name", "client__first_name", "client__middle_name", "note")
    list_filter = ("document_type", "is_original", "document_date", "received_date")
    readonly_fields = ("view_file",)
    fields = ("client", "document_type", "title", "document_date", "received_date", "is_original", "file", "view_file", "note")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        ensure_asset_for_instance(obj, user=request.user, reason="Збережено документ досьє клієнта")

    def view_file(self, obj):
        if obj and obj.file:
            asset = asset_for_instance(obj)
            url = file_platform_url(asset) if asset else viewer_url(obj.file.path, title=obj.title or obj.file.name)
            return format_html('<a class="button" href="{}" target="_blank">👁 Перегляд / друк / версії</a>', url)
        return "Файл ще не додано"
    view_file.short_description = "Перегляд"
