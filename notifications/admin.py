from django.contrib import admin
from services.admin_search import UniversalSearchAdminMixin
from .models import NotificationLog


@admin.register(NotificationLog)
class NotificationLogAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    list_display = (
        "created_at",
        "title",
        "channel",
        "status",
        "sent_at",
    )

    list_filter = (
        "channel",
        "status",
        "created_at",
    )

    search_fields = (
        "title",
        "message",
        "related_object",
        "error_message",
    )

    readonly_fields = (
        "created_at",
        "sent_at",
    )