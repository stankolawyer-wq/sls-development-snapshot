import os

from django.contrib import admin, messages
from services.admin_search import UniversalSearchAdminMixin
from django.urls import path, reverse
from django.shortcuts import redirect
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .models import Case, CaseParticipant
from hearings.models import Hearing
from tasks.models import Task
from documents.models import Document
from payments.models import Payment
from document_generation.services import (
    generate_case_card,
    generate_case_cover,
)
from sls_document_viewer.engine import viewer_url


class CaseParticipantInline(admin.TabularInline):
    model = CaseParticipant
    extra = 1
    fields = (
        "sort_order",
        "participant_type",
        "full_name",
        "company_name",
        "birth_date",
        "tax_number",
        "edrpou",
        "address",
        "phone",
        "email",
        "procedural_status",
        "custom_procedural_status",
        "note",
    )


class HearingInline(admin.TabularInline):
    model = Hearing
    extra = 0
    fields = ("hearing_date", "hearing_time", "court_name", "judge_name", "courtroom", "result", "next_hearing", "note")


class TaskInline(admin.TabularInline):
    model = Task
    extra = 0
    fields = ("title", "deadline", "priority", "status", "description")


class DocumentInline(admin.TabularInline):
    model = Document
    extra = 1
    show_change_link = True

    fields = (
        "document_type",
        "title",
        "document_number",
        "document_date",
        "author",
        "file",
        "view_file",
        "open_folder_button",
        "note",
    )

    readonly_fields = (
        "view_file",
        "open_folder_button",
    )

    def view_file(self, obj):
        if obj and obj.pk and obj.file:
            return format_html(
                '<a class="button" href="{}" target="_blank">👁 Preview / друк</a>',
                viewer_url(obj.file.path, title=obj.title or obj.file.name) if hasattr(obj.file, 'path') else obj.file.url
            )
        return "Після збереження"

    view_file.short_description = "Перегляд"

    def open_folder_button(self, obj):
        if obj and obj.pk:
            return format_html(
                '<a class="button" href="/admin/documents/document/{}/open-folder/">📂 Відкрити папку</a>',
                obj.pk
            )
        return "Після збереження"

    open_folder_button.short_description = "Папка"


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    fields = ("payment_date", "amount", "payment_type", "status", "note")


@admin.register(Case)
class CaseAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    autocomplete_fields = ("client", "contract", "intake")

    list_display = (
        "case_code_display", "case_type", "party_display", "contract", "intake", "court_case_number",
        "subject", "court_name", "judge_name", "status", "stage", "result",
        "archive_status", "contract_amount", "paid_amount", "debt_amount"
    )

    search_fields = (
        "case_number", "case_sequence", "court_case_number", "subject", "court_name", "judge_name",
        "appeal_court_name", "appeal_judge_name", "cassation_court_name", "cassation_judge_name",
        "client__last_name", "client__first_name", "client__client_number", "client__company_name",
        "client__company_edrpou", "contract__contract_number",
        "intake__last_name", "intake__first_name", "intake__middle_name", "intake__company_name", "intake__phone",
        "intake__service_number", "intake__title",
        "participants__full_name", "participants__company_name", "participants__tax_number",
        "participants__edrpou", "participants__address", "participants__phone", "participants__email",
    )

    list_filter = (
        "case_type", "status", "stage", "result", "appeal_result", "cassation_result", "court_fee_paid",
        "archive_status", "category", "is_non_property_claim"
    )

    readonly_fields = ("case_code_display", "case_number", "case_sequence", "documents_panel", "folder_path")

    fieldsets = (
        ("Тип та підстава справи", {
            "fields": ("case_code_display", "case_type", "client", "contract", "intake", "service_type")
        }),
        ("Основне", {"fields": ("subject", "category")}),
        ("Суд", {"fields": ("court_case_number", "court_name", "judge_name", "status", "stage", "result")}),
        ("Характер позову", {"fields": ("is_non_property_claim", "claim_amount")}),
        ("Строки", {"fields": ("open_date", "next_hearing", "deadline", "date_closed")}),
        ("Апеляційне провадження", {"fields": ("appeal_court_name", "appeal_judge_name", "appeal_filed_date", "appeal_open_date", "appeal_review_date", "appeal_result")}),
        ("Касаційне провадження", {"fields": ("cassation_court_name", "cassation_judge_name", "cassation_filed_date", "cassation_open_date", "cassation_review_date", "cassation_result")}),
        ("Фінанси бюро", {"fields": ("service_price", "service_paid")}),
        ("Судовий збір / судові витрати", {"fields": ("court_fee_amount", "court_fee_paid", "court_fee_payment_date", "court_fee_note")}),
        ("Виконавче провадження", {"fields": ("enforcement_status", "enforcement_number")}),
        ("Документи", {"fields": ("documents_panel",)}),
        ("Система", {"fields": ("case_number", "case_sequence", "folder_path", "archive_status", "is_archived", "lawyer", "note")}),
    )

    inlines = [CaseParticipantInline, HearingInline, TaskInline, DocumentInline, PaymentInline]

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("<int:case_id>/generate-card/", self.admin_site.admin_view(self.generate_card_view), name="case-generate-card"),
            path("<int:case_id>/generate-cover/", self.admin_site.admin_view(self.generate_cover_view), name="case-generate-cover"),
            path("<int:case_id>/open-folder/", self.admin_site.admin_view(self.open_folder_view), name="case-open-folder"),
        ]
        return custom_urls + urls

    def documents_panel(self, obj):
        if not obj or not obj.pk:
            return "Збережіть судову справу"

        card_url = reverse("admin:case-generate-card", args=[obj.pk])
        cover_url = reverse("admin:case-generate-cover", args=[obj.pk])
        folder_url = reverse("admin:case-open-folder", args=[obj.pk])

        return format_html(
            '<div style="display:flex; flex-direction:column; gap:8px; max-width:340px;">'
            '<a class="button" href="{}">📄 Картка справи</a>'
            '<a class="button" href="{}">🗂 Обкладинка</a>'
            '<a class="button" href="{}">📂 Відкрити папку</a>'
            '<a class="button" style="color:#111 !important;font-weight:800;" href="/document-platform/?object_type=case&object_id={}">🧠 SLS Document Platform</a>'
            '</div>',
            card_url,
            cover_url,
            folder_url,
            obj.pk,
        )
    documents_panel.short_description = "Документи справи"

    def open_folder_view(self, request, case_id):
        case = Case.objects.get(pk=case_id)
        if case.folder_path and os.path.exists(case.folder_path):
            os.startfile(case.folder_path)
            self.message_user(request, "Папку судової справи відкрито.", messages.SUCCESS)
        else:
            self.message_user(request, "Папка судової справи не знайдена.", messages.ERROR)
        return redirect(f"/admin/cases/case/{case_id}/change/")


    def generate_cover_view(self, request, case_id):
        case = Case.objects.get(pk=case_id)
        try:
            path = generate_case_cover(case, request=request)
            self.message_user(request, f"Обкладинку судової справи створено: {path}", messages.SUCCESS)
            return redirect(viewer_url(path, title="Обкладинка судової справи", return_url=f"/admin/cases/case/{case_id}/change/", source=case.case_code()))
        except Exception as error:
            self.message_user(request, f"Помилка створення обкладинки: {error}", messages.ERROR)
        return redirect(f"/admin/cases/case/{case_id}/change/")

    def generate_card_view(self, request, case_id):
        case = Case.objects.get(pk=case_id)
        try:
            path = generate_case_card(case)
            self.message_user(request, f"Картку справи створено: {path}", messages.SUCCESS)
            return redirect(viewer_url(path, title="Картка судової справи", return_url=f"/admin/cases/case/{case_id}/change/", source=case.case_code()))
        except Exception as error:
            self.message_user(request, f"Помилка створення картки справи: {error}", messages.ERROR)
        return redirect(f"/admin/cases/case/{case_id}/change/")


    def case_code_display(self, obj):
        return obj.case_code() if obj and obj.pk else "Буде присвоєно після збереження"
    case_code_display.short_description = "№ судової справи SLS"

    def party_display(self, obj):
        return obj.subject_display_name()
    party_display.short_description = "Клієнт / особа"

    def contract_amount(self, obj):
        return f"{obj.total_contract_amount():,.0f} грн"
    contract_amount.short_description = "Сума"

    def paid_amount(self, obj):
        return f"{obj.total_paid():,.0f} грн"
    paid_amount.short_description = "Сплачено"

    def debt_amount(self, obj):
        debt = obj.debt()
        return f"🔴 {debt:,.0f} грн" if debt > 0 else "🟢 Оплачено"
    debt_amount.short_description = "Борг"
