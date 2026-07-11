from django.contrib import admin
from django.utils.html import format_html

from .models import FileAsset, FileAuditEvent, FileVersion
from .services import viewer_url


class FileVersionInline(admin.TabularInline):
    model = FileVersion
    extra = 0
    readonly_fields = ("version_number", "original_name", "mime_type", "size", "sha256", "reason", "is_current", "created_by", "created_at")
    fields = readonly_fields
    can_delete = False
    show_change_link = True


@admin.register(FileAsset)
class FileAssetAdmin(admin.ModelAdmin):
    list_display = ("title", "extension", "size", "source_label", "updated_at", "open_viewer")
    search_fields = ("title", "original_name", "current_path", "sha256", "source_label")
    list_filter = ("extension", "mime_type", "is_active")
    readonly_fields = ("id", "original_name", "extension", "mime_type", "size", "sha256", "created_at", "updated_at", "open_viewer")
    inlines = [FileVersionInline]

    def open_viewer(self, obj):
        if not obj:
            return "—"
        return format_html('<a class="button" target="_blank" href="{}">👁 Перегляд / версії</a>', viewer_url(obj))
    open_viewer.short_description = "Перегляд"


@admin.register(FileVersion)
class FileVersionAdmin(admin.ModelAdmin):
    list_display = ("asset", "version_number", "original_name", "size", "is_current", "created_by", "created_at")
    search_fields = ("asset__title", "original_name", "sha256")
    list_filter = ("is_current", "extension", "mime_type")
    readonly_fields = [field.name for field in FileVersion._meta.fields]


@admin.register(FileAuditEvent)
class FileAuditEventAdmin(admin.ModelAdmin):
    list_display = ("asset", "action", "version", "user", "ip_address", "created_at")
    search_fields = ("asset__title", "user__username")
    list_filter = ("action", "created_at")
    readonly_fields = [field.name for field in FileAuditEvent._meta.fields]
