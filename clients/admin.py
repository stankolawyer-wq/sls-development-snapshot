import os

from django.contrib import admin, messages
from services.admin_search import UniversalSearchAdminMixin
from django.urls import path, reverse
from django.shortcuts import redirect, render
from django.utils.html import format_html

from sls_document_viewer.engine import viewer_url
from .models import Client
from cases.models import Case
from contracts.models import Contract
from payments.models import Payment
from family.models import FamilyMember
from client_documents.models import ClientDocument
from document_generation.services import generate_dossier_questionnaire


class ContractInline(admin.TabularInline):
    model = Contract
    extra = 0
    fields = ("contract_code_readonly", "contract_date", "status", "contract_link")
    readonly_fields = ("contract_code_readonly", "contract_link")
    show_change_link = True

    def contract_code_readonly(self, obj):
        return obj.contract_code() if obj and obj.pk else "Після збереження"
    contract_code_readonly.short_description = "№ договору"

    def contract_link(self, obj):
        if obj and obj.pk:
            url = reverse("admin:contracts_contract_change", args=[obj.pk])
            return format_html('<a class="button" href="{}">Відкрити</a>', url)
        return ""
    contract_link.short_description = "Картка"


class CaseInline(admin.TabularInline):
    model = Case
    extra = 0
    fields = ("case_code_readonly", "contract", "court_case_number", "subject", "court_name", "stage", "archive_status", "case_link", "case_folder_link")
    readonly_fields = ("case_code_readonly", "case_link", "case_folder_link")
    show_change_link = True

    def case_code_readonly(self, obj):
        return obj.case_code() if obj and obj.pk else "Після збереження"
    case_code_readonly.short_description = "№ судової справи SLS"

    def case_link(self, obj):
        if obj and obj.pk:
            url = reverse("admin:cases_case_change", args=[obj.pk])
            return format_html('<a class="button" href="{}">👁 Відкрити</a>', url)
        return ""
    case_link.short_description = "Картка"

    def case_folder_link(self, obj):
        if obj and obj.pk:
            url = reverse("admin:case-open-folder", args=[obj.pk])
            return format_html('<a class="button" href="{}">📂 Папка</a>', url)
        return ""
    case_folder_link.short_description = "Папка"


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    fields = ("case", "payment_date", "amount", "payment_type", "status", "note")


class ClientDocumentInline(admin.TabularInline):
    model = ClientDocument
    extra = 0
    fields = ("document_type", "title", "document_date", "received_date", "is_original", "file", "view_file", "note")
    readonly_fields = ("view_file",)

    def view_file(self, obj):
        if obj and obj.file:
            return format_html('<a class="button" href="{}" target="_blank">👁 Preview / друк</a>', viewer_url(obj.file.path, title=getattr(obj, 'title', '') or obj.file.name) if hasattr(obj.file, 'path') else obj.file.url)
        return "Файл ще не додано"
    view_file.short_description = "Перегляд"


class FamilyMemberInline(admin.TabularInline):
    model = FamilyMember
    extra = 0
    fields = ("relation", "last_name", "first_name", "middle_name", "birth_date", "rnokpp", "note")


@admin.register(Client)
class ClientAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    list_display = ("formatted_client_number", "dossier_date", "client_type", "subject_display", "phone", "contracts_total", "paid_total", "debt_total")
    search_fields = (
        "client_number", "client_year",
        "last_name", "first_name", "middle_name", "phone", "email", "tax_number",
        "company_name", "company_edrpou",
        "company_representative_last_name", "company_representative_first_name", "company_representative_middle_name",
        "fop_record_number",
    )
    list_filter = ("client_type", "client_year", "source", "is_idp", "is_ubd", "is_pensioner", "is_military", "is_disabled")
    readonly_fields = (
        "client_year",
        "documents_panel",
        "client_360_panel",
        "folder_path",
        "contracts_total",
        "paid_total",
        "debt_total",
    )

    fieldsets = (
        ("Досьє", {"fields": ("client_number", "dossier_date", "client_year", "client_type")}),
        ("Фізична особа / ФОП", {"fields": ("last_name", "first_name", "middle_name", "birth_date", "tax_number", "passport")}),
        ("Відомості про ФОП", {"fields": ("fop_registration_date", "fop_record_number", "fop_kved", "fop_tax_address")}),
        ("Юридична особа", {"fields": (
            "company_name", "company_edrpou", "company_address",
            "company_representative_last_name", "company_representative_first_name", "company_representative_middle_name",
            "company_representative_position", "company_representative_basis",
        )}),
        ("Контакти", {"fields": ("phone", "phone_extra", "email")}),
        ("Зареєстроване місце проживання / адреса фізичної особи", {"fields": ("registered_region", "registered_district", "registered_city", "registered_street", "registered_house", "registered_apartment", "registered_zip_code")}),
        ("Фактичне місце проживання", {"fields": ("same_address", "actual_region", "actual_district", "actual_city", "actual_street", "actual_house", "actual_apartment", "actual_zip_code")}),
        ("Додаткові відомості", {"fields": ("is_idp", "is_ubd", "is_pensioner", "is_military", "is_disabled", "source")}),
        ("Банківські реквізити", {"fields": ("iban", "bank_name")}),
        ("Фінансовий підсумок", {"fields": ("contracts_total", "paid_total", "debt_total")}),
        ("Документи", {"fields": ("documents_panel",)}),
        ("Client 360", {"fields": ("client_360_panel",)}),
        ("Система", {"fields": ("folder_path", "note")}),
    )

    inlines = [ContractInline, CaseInline, PaymentInline, ClientDocumentInline, FamilyMemberInline]

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("<int:client_id>/open-folder/", self.admin_site.admin_view(self.open_folder_view), name="client-open-folder"),
            path("<int:client_id>/generate-questionnaire/", self.admin_site.admin_view(self.generate_questionnaire_view), name="client-generate-questionnaire"),
            path("<int:client_id>/360/", self.admin_site.admin_view(self.client_360_view), name="client-360"),
        ]
        return custom_urls + urls

    def documents_panel(self, obj):
        if not obj or not obj.pk:
            return "Збережіть досьє"
        folder_url = reverse("admin:client-open-folder", args=[obj.pk])
        questionnaire_url = reverse("admin:client-generate-questionnaire", args=[obj.pk])
        client_360_url = reverse("admin:client-360", args=[obj.pk])
        return format_html(
            '<div style="display:flex; flex-direction:column; gap:8px; max-width:300px;">'
            '<a class="button" href="{}">🧭 Client 360</a>'
            '<a class="button" href="{}">📄 Анкета</a>'
            '<a class="button" href="{}">📂 Відкрити папку досьє</a>'
            '</div>',
            client_360_url,
            questionnaire_url,
            folder_url,
        )
    documents_panel.short_description = "Документи досьє"


    def client_360_panel(self, obj):
        if not obj or not obj.pk:
            return "Збережіть досьє, щоб відкрити Client 360."

        url = reverse("admin:client-360", args=[obj.pk])
        return format_html(
            '<a class="button" href="{}" style="min-width:260px;">🧭 Відкрити Client 360</a>',
            url,
        )
    client_360_panel.short_description = "Єдина картка клієнта"

    def client_360_view(self, request, client_id):
        from django.db.models import Q
        from intakes.models import Intake
        from documents.models import Document
        from hearings.models import Hearing
        from tasks.models import Task
        from calendar_events.models import CalendarEvent

        client = Client.objects.get(pk=client_id)

        contracts = client.contracts.all().order_by("-contract_date", "-id")
        cases = client.court_cases.select_related("contract", "intake").order_by("archive_status", "-created_at")
        intakes = Intake.objects.filter(client=client).order_by("-date", "-id")[:20]
        payments = client.payments.select_related("case", "intake").order_by("-payment_date", "-id")[:30]
        client_documents = client.client_documents.all().order_by("-document_date", "-created_at")[:20]
        case_documents = Document.objects.filter(case__client=client).select_related("case").order_by("-document_date", "-created_at")[:20]
        hearings = Hearing.objects.filter(case__client=client).select_related("case").order_by("hearing_date", "hearing_time")[:12]
        tasks = Task.objects.filter(Q(client=client) | Q(case__client=client) | Q(intake__client=client)).select_related("client", "case", "intake").order_by("status", "deadline", "deadline_time")[:20]
        events = CalendarEvent.objects.filter(Q(client=client) | Q(case__client=client)).select_related("client", "case").order_by("event_date", "event_time")[:20]
        family_members = client.family_members.all().order_by("relation", "last_name", "first_name")[:20]

        timeline = []

        def add_timeline(item_date, icon, title, subtitle, url=""):
            if item_date:
                timeline.append({
                    "date": item_date,
                    "icon": icon,
                    "title": title,
                    "subtitle": subtitle,
                    "url": url,
                })

        add_timeline(client.dossier_date, "👤", "Створено досьє", client.subject_name(), reverse("admin:clients_client_change", args=[client.pk]))
        for intake in intakes:
            add_timeline(intake.date, "📥", intake.code(), intake.title, reverse("admin:intakes_intake_change", args=[intake.pk]))
        for contract in contracts[:10]:
            add_timeline(contract.contract_date, "📑", f"Договір {contract.contract_code()}", contract.get_status_display(), reverse("admin:contracts_contract_change", args=[contract.pk]))
        for case in cases[:15]:
            add_timeline(case.created_at.date() if case.created_at else None, "⚖", f"Судова справа {case.case_code()}", case.subject, reverse("admin:cases_case_change", args=[case.pk]))
        for payment in payments:
            add_timeline(payment.payment_date, "💰", f"{payment.amount} грн", payment.get_payment_type_display(), reverse("admin:payments_payment_change", args=[payment.pk]))
        for hearing in hearings:
            add_timeline(hearing.hearing_date, "📅", "Судове засідання", hearing.case.case_code(), reverse("admin:hearings_hearing_change", args=[hearing.pk]))

        timeline = sorted(timeline, key=lambda item: item["date"], reverse=True)[:30]

        context = {
            **self.admin_site.each_context(request),
            "title": f"Client 360 — {client.subject_name()}",
            "client": client,
            "contracts": contracts,
            "cases": cases,
            "intakes": intakes,
            "payments": payments,
            "client_documents": client_documents,
            "case_documents": case_documents,
            "hearings": hearings,
            "tasks": tasks,
            "events": events,
            "family_members": family_members,
            "timeline": timeline,
            "total_amount": client.total_contract_amount(),
            "total_paid": client.total_paid(),
            "debt": client.debt(),
        }
        return render(request, "admin/clients/client_360.html", context)

    def open_folder_view(self, request, client_id):
        client = Client.objects.get(pk=client_id)
        if client.folder_path and os.path.exists(client.folder_path):
            os.startfile(client.folder_path)
            self.message_user(request, "Папку досьє відкрито.", messages.SUCCESS)
        else:
            self.message_user(request, "Папка досьє не знайдена.", messages.ERROR)
        return redirect(f"/admin/clients/client/{client_id}/change/")

    def generate_questionnaire_view(self, request, client_id):
        client = Client.objects.get(pk=client_id)
        try:
            path = generate_dossier_questionnaire(client)
            self.message_user(request, f"Анкету досьє створено: {path}", messages.SUCCESS)
            return redirect(viewer_url(path, title="Анкета досьє", return_url=f"/admin/clients/client/{client_id}/change/", source=client.dossier_number()))
        except Exception as error:
            self.message_user(request, f"Помилка створення анкети досьє: {error}", messages.ERROR)
        return redirect(f"/admin/clients/client/{client_id}/change/")

    @admin.display(description="Нараховано")
    def contracts_total(self, obj):
        return f"{obj.total_contract_amount():,.0f} грн"

    @admin.display(description="Сплачено")
    def paid_total(self, obj):
        return f"{obj.total_paid():,.0f} грн"

    @admin.display(description="Борг")
    def debt_total(self, obj):
        debt = obj.debt()
        return f"🔴 {debt:,.0f} грн" if debt > 0 else "🟢 Оплачено"

    def formatted_client_number(self, obj):
        return obj.dossier_number()
    formatted_client_number.short_description = "Номер досьє"

    def subject_display(self, obj):
        return obj.subject_name()
    subject_display.short_description = "Клієнт / суб'єкт"
