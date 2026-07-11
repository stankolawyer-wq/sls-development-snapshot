import os
from django.contrib import admin, messages
from services.admin_search import UniversalSearchAdminMixin
from django.urls import path, reverse
from django.shortcuts import redirect
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from clients.models import Client
from .models import Intake, IntakeDocument
from document_generation.services import generate_intake_questionnaire, generate_intake_cover
from sls_document_viewer.engine import viewer_url
from tasks.models import Task


class IntakeDocumentInline(admin.TabularInline):
    model = IntakeDocument
    extra = 0

    fields = (
        "document_kind",
        "title",
        "file",
        "view_file",
        "note",
    )

    readonly_fields = (
        "view_file",
    )

    def view_file(self, obj):
        if obj and obj.file:
            return format_html(
                '<a class="button" href="{}" target="_blank">👁 Переглянути</a>',
                obj.file.url
            )

        return "Файл ще не додано"

    view_file.short_description = "Перегляд"


class TaskInline(admin.TabularInline):
    model = Task
    extra = 0

    fields = (
        "task_type",
        "title",
        "deadline",
        "deadline_time",
        "reminder_date",
        "priority",
        "status",
        "description",
    )

    verbose_name = "Завдання / нагадування"
    verbose_name_plural = "Завдання та нагадування"


@admin.register(Intake)
class IntakeAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    autocomplete_fields = ("client",)
    list_display = (
        "code_display",
        "date",
        "person_display",
        "client_type",
        "phone_display",
        "client_type",
        "intake_type_display_extended",
        "source",
        "title",
        "deadline",
        "deadline_time",
        "price",
        "is_paid",
        "status",
        "result",
    )

    list_filter = (
        "client_type",
        "intake_type",
        "requires_document_review",
        "source",
        "status",
        "result",
        "is_paid",
        "date",
        "deadline",
    )

    search_fields = (
        "intake_number",
        "consultation_number",
        "service_number",
        "title",
        "description",
        "last_name",
        "first_name",
        "middle_name",
        "phone",
        "company_name",
        "company_edrpou",
        "company_representative_last_name",
        "company_representative_first_name",
        "fop_record_number",
        "client__last_name",
        "client__first_name",
        "client__middle_name",
        "client__phone",
        "client__company_name",
        "client__company_edrpou",
    )

    readonly_fields = (
        "intake_number",
        "consultation_number",
        "service_number",
        "folder_path",
        "client_panel",
        "documents_panel",
        "tasks_hint",
    )

    fieldsets = (
        ("Реєстрація звернення", {
            "fields": (
                "intake_number",
                "intake_year",
                "consultation_number",
                "consultation_year",
                "service_number",
                "service_year",
                "date",
                "intake_type",
                "requires_document_review",
                "source",
                "status",
            )
        }),
        ("Особа, яка звернулася", {
            "fields": (
                "client",
                "use_existing_client_data",
                "client_type",
                "last_name",
                "first_name",
                "middle_name",
                "phone",
                "email",
                "client_panel",
            )
        }),
        ("Відомості про ФОП", {
            "fields": (
                "fop_registration_date",
                "fop_record_number",
                "fop_kved",
                "fop_tax_address",
            )
        }),
        ("Юридична особа", {
            "fields": (
                "company_name",
                "company_edrpou",
                "company_address",
                "company_representative_last_name",
                "company_representative_first_name",
                "company_representative_middle_name",
                "company_representative_position",
                "company_representative_basis",
            )
        }),
        ("Суть звернення", {
            "fields": (
                "title",
                "description",
                "deadline",
                "deadline_time",
            )
        }),
        ("Фінанси", {
            "fields": (
                "price",
                "is_paid",
            )
        }),
        ("Результат виконання", {
            "fields": (
                "result",
                "result_note",
            )
        }),
        ("Завдання та нагадування", {
            "fields": (
                "tasks_hint",
            )
        }),
        ("Документи", {
            "fields": (
                "documents_panel",
            )
        }),
        ("Система", {
            "fields": (
                "folder_path",
                "note",
            )
        }),
    )

    inlines = [
        IntakeDocumentInline,
        TaskInline,
    ]

    def get_urls(self):
        urls = super().get_urls()

        custom_urls = [
            path(
                "<int:intake_id>/generate-questionnaire/",
                self.admin_site.admin_view(self.generate_questionnaire_view),
                name="intake-questionnaire",
            ),
            path(
                "<int:intake_id>/generate-cover/",
                self.admin_site.admin_view(self.generate_cover_view),
                name="intake-cover",
            ),
            path(
                "<int:intake_id>/open-folder/",
                self.admin_site.admin_view(self.open_folder_view),
                name="intake-open-folder",
            ),
            path(
                "<int:intake_id>/convert-to-client/",
                self.admin_site.admin_view(self.convert_to_client_view),
                name="intake-convert-to-client",
            ),
        ]

        return custom_urls + urls

    def tasks_hint(self, obj):
        if not obj or not obj.pk:
            return "Збережіть звернення, щоб додати завдання."
        return "Завдання додаються нижче у блоці «Завдання та нагадування». Для консультації з вивченням документів створіть завдання типу «Вивчення документів» із датою та часом наступної дії."

    tasks_hint.short_description = "Пояснення"

    def client_panel(self, obj):
        if not obj or not obj.pk:
            return "Збережіть звернення."

        if obj.client:
            client_url = reverse("admin:clients_client_change", args=[obj.client.pk])
            return format_html(
                '<a class="button" href="{}">👤 Відкрити картку клієнта</a>',
                client_url
            )

        convert_url = reverse("admin:intake-convert-to-client", args=[obj.pk])

        return format_html(
            '<a class="button" href="{}">👤 Перетворити на досьє</a>',
            convert_url
        )

    client_panel.short_description = ""

    def documents_panel(self, obj):
        if not obj or not obj.pk:
            return "Збережіть звернення."

        questionnaire_url = reverse("admin:intake-questionnaire", args=[obj.pk])
        cover_url = reverse("admin:intake-cover", args=[obj.pk])
        folder_url = reverse("admin:intake-open-folder", args=[obj.pk])

        buttons = []
        buttons.append(f'<a class="button" href="{questionnaire_url}">📄 Анкета</a>')
        if obj.intake_type == "single_service":
            buttons.append(f'<a class="button" href="{cover_url}">🗂 Обкладинка</a>')

        if obj.intake_type == "consultation":
            buttons.append('<span class="button" style="opacity:0.45;">📄 Висновок</span>')

        elif obj.intake_type == "single_service":
            buttons.append('<span class="button" style="opacity:0.45;">📄 Позов</span>')
            buttons.append('<span class="button" style="opacity:0.45;">📄 Заява</span>')
            buttons.append('<span class="button" style="opacity:0.45;">📄 Інший процесуальний документ</span>')

        elif obj.intake_type == "court_case":
            buttons.append('<span class="button" style="opacity:0.45;">📄 Договір</span>')
            buttons.append('<span class="button" style="opacity:0.45;">📄 Позов</span>')
            buttons.append('<span class="button" style="opacity:0.45;">📄 Відзив</span>')
            buttons.append('<span class="button" style="opacity:0.45;">📄 Заява</span>')
            buttons.append('<span class="button" style="opacity:0.45;">📄 Інший процесуальний документ</span>')

        buttons.append(f'<a class="button" href="{folder_url}">📂 Відкрити папку</a>')

        html = (
            '<div style="display:flex; flex-direction:column; gap:8px; max-width:260px;">'
            + "".join(buttons)
            + "</div>"
        )

        return mark_safe(html)

    documents_panel.short_description = ""

    def convert_to_client_view(self, request, intake_id):
        intake = Intake.objects.get(pk=intake_id)

        if intake.client:
            self.message_user(
                request,
                "Це звернення вже прив’язане до досьє.",
                messages.WARNING
            )
            return redirect(f"/admin/intakes/intake/{intake_id}/change/")

        if not intake.last_name or not intake.first_name:
            self.message_user(
                request,
                "Для створення досьє потрібно вказати хоча б прізвище та ім’я.",
                messages.ERROR
            )
            return redirect(f"/admin/intakes/intake/{intake_id}/change/")

        client = Client.objects.create(
            client_type=intake.client_type,
            last_name=intake.last_name,
            first_name=intake.first_name,
            middle_name=intake.middle_name,
            phone=intake.phone,
            email=intake.email,
            fop_registration_date=intake.fop_registration_date,
            fop_record_number=intake.fop_record_number,
            fop_kved=intake.fop_kved,
            fop_tax_address=intake.fop_tax_address,
            company_name=intake.company_name,
            company_edrpou=intake.company_edrpou,
            company_address=intake.company_address,
            company_representative_last_name=intake.company_representative_last_name,
            company_representative_first_name=intake.company_representative_first_name,
            company_representative_middle_name=intake.company_representative_middle_name,
            company_representative_position=intake.company_representative_position,
            company_representative_basis=intake.company_representative_basis,
            dossier_date=intake.date,
            client_year=intake.date.year if intake.date else None,
            source=intake.source if intake.source in dict(Client.SOURCE_CHOICES) else "other",
            note=f"Створено зі звернення {intake.code()}. {intake.title}",
        )

        intake.client = client
        intake.use_existing_client_data = True
        intake.save()

        self.message_user(
            request,
            f"Досьє створено: {client}",
            messages.SUCCESS
        )

        return redirect(f"/admin/clients/client/{client.pk}/change/")

    def generate_cover_view(self, request, intake_id):
        intake = Intake.objects.get(pk=intake_id)

        if intake.intake_type != "single_service":
            self.message_user(
                request,
                "Обкладинка доступна для разової послуги.",
                messages.WARNING
            )
            return redirect(f"/admin/intakes/intake/{intake_id}/change/")

        try:
            path = generate_intake_cover(intake, request=request)

            self.message_user(
                request,
                f"Обкладинку створено: {path}",
                messages.SUCCESS
            )
            return redirect(viewer_url(path, title="Обкладинка разової послуги", return_url=f"/admin/intakes/intake/{intake_id}/change/", source=intake.code()))

        except Exception as error:
            self.message_user(
                request,
                f"Помилка створення обкладинки: {error}",
                messages.ERROR
            )

        return redirect(f"/admin/intakes/intake/{intake_id}/change/")

    def generate_questionnaire_view(self, request, intake_id):
        intake = Intake.objects.get(pk=intake_id)

        try:
            path = generate_intake_questionnaire(intake)

            self.message_user(
                request,
                f"Анкету створено: {path}",
                messages.SUCCESS
            )
            return redirect(viewer_url(path, title="Анкета звернення", return_url=f"/admin/intakes/intake/{intake_id}/change/", source=intake.code()))

        except Exception as error:
            self.message_user(
                request,
                f"Помилка створення анкети: {error}",
                messages.ERROR
            )

        return redirect(f"/admin/intakes/intake/{intake_id}/change/")

    def open_folder_view(self, request, intake_id):
        intake = Intake.objects.get(pk=intake_id)

        if intake.folder_path and os.path.exists(intake.folder_path):
            os.startfile(intake.folder_path)

            self.message_user(
                request,
                "Папку відкрито.",
                messages.SUCCESS
            )
        else:
            self.message_user(
                request,
                "Папка не знайдена.",
                messages.ERROR
            )

        return redirect(f"/admin/intakes/intake/{intake_id}/change/")

    def code_display(self, obj):
        return obj.code()

    code_display.short_description = "№"

    def person_display(self, obj):
        return obj.person_full_name()

    person_display.short_description = "Особа"

    def intake_type_display_extended(self, obj):
        return obj.intake_type_display_extended()

    intake_type_display_extended.short_description = "Тип"

    def phone_display(self, obj):
        if obj.client and obj.client.phone:
            return obj.client.phone
        return obj.phone

    phone_display.short_description = "Телефон"
