import os

from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path
from django.utils.html import format_html

from services.admin_search import UniversalSearchAdminMixin
from sls_document_viewer.engine import viewer_url
from sls_file_platform.services import asset_for_instance, ensure_asset_for_instance, viewer_url as file_platform_url

from .models import Document


@admin.register(Document)
class DocumentAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    list_display = ("title", "case", "document_type", "document_number", "document_date", "author", "folder_display", "view_file")
    list_filter = ("document_type", "document_date")
    search_fields = (
        "title", "document_number", "author", "note", "case__case_number", "case__case_sequence",
        "case__court_case_number", "case__subject", "case__client__client_number", "case__client__last_name",
        "case__client__first_name", "case__client__middle_name", "case__client__company_name",
        "case__client__company_edrpou", "case__client__phone", "case__client__tax_number",
        "case__intake__last_name", "case__intake__first_name", "case__intake__middle_name",
        "case__intake__company_name", "case__intake__company_edrpou", "case__intake__phone",
    )
    readonly_fields = ("folder_display", "view_file", "open_folder_button")
    fields = ("case", "document_type", "folder_display", "title", "document_number", "document_date", "author", "file", "view_file", "open_folder_button", "note")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        ensure_asset_for_instance(obj, user=request.user, reason="Збережено документ судової справи")

    def get_urls(self):
        return [path("<int:document_id>/open-folder/", self.admin_site.admin_view(self.open_folder_view), name="document-open-folder")] + super().get_urls()

    def folder_display(self, obj):
        return obj.target_folder_name() if obj and obj.document_type else "Папка буде визначена після вибору типу документа"
    folder_display.short_description = "Папка збереження"

    def view_file(self, obj):
        if obj and obj.file:
            asset = asset_for_instance(obj)
            url = file_platform_url(asset) if asset else viewer_url(obj.file.path, title=obj.title or obj.file.name)
            return format_html('<a class="button" href="{}" target="_blank">👁 Перегляд / друк / версії</a>', url)
        return "Файл ще не додано"
    view_file.short_description = "Перегляд"

    def open_folder_button(self, obj):
        if not obj or not obj.pk:
            return "Збережіть документ"
        return format_html('<a class="button" href="{}">📂 Відкрити папку документа</a>', f"/admin/documents/document/{obj.pk}/open-folder/")
    open_folder_button.short_description = "Папка документа"

    def open_folder_view(self, request, document_id):
        document = Document.objects.get(pk=document_id)
        folder_path = document.file_folder_path()
        if folder_path and os.path.exists(folder_path):
            os.startfile(folder_path)
            self.message_user(request, "Папку документа відкрито.", messages.SUCCESS)
        else:
            self.message_user(request, "Папку документа не знайдено.", messages.ERROR)
        return redirect(f"/admin/documents/document/{document_id}/change/")
