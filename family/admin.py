from django.contrib import admin
from services.admin_search import UniversalSearchAdminMixin
from .models import FamilyMember


@admin.register(FamilyMember)
class FamilyMemberAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    list_display = (
        "client",
        "relation",
        "last_name",
        "first_name",
        "birth_date",
    )

    search_fields = (
        "last_name",
        "first_name",
        "client__last_name",
    )