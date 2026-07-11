import os
from decimal import Decimal

from django.contrib import admin, messages
from services.admin_search import UniversalSearchAdminMixin
from django.urls import path, reverse, NoReverseMatch
from django.shortcuts import redirect
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .models import Contract
from document_generation.services import (
    generate_contract_docx,
    generate_contract_financial_history_docx,
)
from sls_document_viewer.engine import viewer_url


def money_ua(value):
    value = value or Decimal("0.00")
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " грн"


def safe_admin_reverse(name, obj_id):
    """Безпечне формування admin URL для кнопок SLS.

    Якщо URL тимчасово недоступний або object id відсутній, сторінка не падає,
    а відповідна кнопка просто не відображається.
    """
    if not obj_id:
        return ""
    try:
        return reverse(name, args=[obj_id])
    except (NoReverseMatch, TypeError, ValueError):
        return ""


@admin.register(Contract)
class ContractAdmin(UniversalSearchAdminMixin, admin.ModelAdmin):
    autocomplete_fields = ("client",)
    list_display = (
        "contract_code_display",
        "client",
        "contract_date",
        "status",
        "total_amount_display",
        "paid_display",
        "debt_display",
    )
    search_fields = (
        "contract_number",
        "contract_year",
        "contract_sequence",
        "client__client_number",
        "client__last_name",
        "client__first_name",
        "client__middle_name",
        "client__phone",
        "client__company_name",
        "client__company_edrpou",
    )
    list_filter = ("status", "contract_date", "contract_year")
    readonly_fields = (
        "contract_code_display",
        "folder_path",
        "documents_panel",
        "total_amount_display",
        "paid_display",
        "debt_display",
        "last_payment_display",
        "court_fee_display",
        "financial_history_panel",
    )

    fieldsets = (
        ("Основне", {
            "fields": (
                "contract_code_display",
                "client",
                "contract_year",
                "contract_sequence",
                "contract_date",
                "status",
            )
        }),
        ("Фінансовий підсумок", {
            "fields": (
                "total_amount_display",
                "paid_display",
                "debt_display",
                "last_payment_display",
                "court_fee_display",
            )
        }),
        ("Фінансова історія", {
            "fields": ("financial_history_panel",)
        }),
        ("Документи", {"fields": ("documents_panel",)}),
        ("Система", {"fields": ("folder_path", "note")}),
    )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<int:contract_id>/generate-docx/",
                self.admin_site.admin_view(self.generate_docx_view),
                name="contract-generate-docx",
            ),
            path(
                "<int:contract_id>/open-folder/",
                self.admin_site.admin_view(self.open_folder_view),
                name="contract-open-folder",
            ),
            path(
                "<int:contract_id>/create-case/",
                self.admin_site.admin_view(self.create_case_view),
                name="contract-create-case",
            ),
            path(
                "<int:contract_id>/export-financial-history/",
                self.admin_site.admin_view(self.export_financial_history_view),
                name="contract-export-financial-history",
            ),
        ]
        return custom_urls + urls

    def contract_code_display(self, obj):
        return obj.contract_code() if obj and obj.pk else "Буде присвоєно після збереження"
    contract_code_display.short_description = "Номер договору"

    def documents_panel(self, obj):
        if not obj or not obj.pk:
            return "Збережіть договір."

        links = [
            (safe_admin_reverse("admin:contract-generate-docx", obj.pk), "📄 Згенерувати DOCX"),
            (safe_admin_reverse("admin:contract-export-financial-history", obj.pk), "📥 Експорт фінансової історії"),
            (safe_admin_reverse("admin:contract-open-folder", obj.pk), "📂 Відкрити папку"),
            (safe_admin_reverse("admin:contract-create-case", obj.pk), "⚖️ Створити судову справу"),
        ]

        buttons = [
            f'<a class="button" href="{url}">{label}</a>'
            for url, label in links
            if url
        ]

        html = (
            '<div style="display:flex; flex-direction:column; gap:8px; max-width:300px;">'
            + "".join(buttons)
            + '</div>'
        )
        return mark_safe(html)
    documents_panel.short_description = ""

    def generate_docx_view(self, request, contract_id):
        contract = Contract.objects.get(pk=contract_id)
        try:
            path = generate_contract_docx(contract)
            self.message_user(request, f"Договір DOCX створено: {path}", messages.SUCCESS)
            return redirect(viewer_url(path, title="Договір", return_url=f"/admin/contracts/contract/{contract_id}/change/", source=str(contract)))
        except Exception as error:
            self.message_user(request, f"Помилка створення договору: {error}", messages.ERROR)
        return redirect(f"/admin/contracts/contract/{contract_id}/change/")

    def export_financial_history_view(self, request, contract_id):
        contract = Contract.objects.get(pk=contract_id)
        try:
            path = generate_contract_financial_history_docx(contract)
            self.message_user(request, f"Фінансову історію експортовано: {path}", messages.SUCCESS)
            return redirect(viewer_url(path, title="Фінансова історія договору", return_url=f"/admin/contracts/contract/{contract_id}/change/", source=str(contract)))
        except Exception as error:
            self.message_user(request, f"Помилка експорту фінансової історії: {error}", messages.ERROR)
        return redirect(f"/admin/contracts/contract/{contract_id}/change/")

    def open_folder_view(self, request, contract_id):
        contract = Contract.objects.get(pk=contract_id)
        if contract.folder_path and os.path.exists(contract.folder_path):
            os.startfile(contract.folder_path)
            self.message_user(request, "Папку договору відкрито.", messages.SUCCESS)
        else:
            self.message_user(request, "Папка договору не знайдена.", messages.ERROR)
        return redirect(f"/admin/contracts/contract/{contract_id}/change/")

    def total_amount_display(self, obj):
        if not obj or not obj.pk:
            return "0,00 грн"
        return money_ua(obj.total_amount())
    total_amount_display.short_description = "Нараховано"

    def paid_display(self, obj):
        if not obj or not obj.pk:
            return "0,00 грн"
        return money_ua(obj.total_paid())
    paid_display.short_description = "Сплачено"

    def debt_display(self, obj):
        if not obj or not obj.pk:
            return "0,00 грн"
        debt = obj.debt()
        if debt > 0:
            return format_html('<span style="color:#b91c1c;font-weight:700;">🔴 {}</span>', money_ua(debt))
        return mark_safe('<span style="color:#047857;font-weight:700;">🟢 Оплачено</span>')
    debt_display.short_description = "Борг"

    def last_payment_display(self, obj):
        if not obj or not obj.pk:
            return "—"
        payment = obj.last_paid_payment()
        if not payment:
            return "—"
        return f"{payment.payment_date} — {money_ua(payment.amount)}"
    last_payment_display.short_description = "Остання оплата"

    def court_fee_display(self, obj):
        if not obj or not obj.pk:
            return "0,00 грн"
        total = obj.court_fee_total()
        return money_ua(total) if total else "0,00 грн"
    court_fee_display.short_description = "Судовий збір / витрати (не дохід бюро)"

    def _payment_admin_url(self, payment):
        if not payment:
            return ""
        if payment.case_id:
            return safe_admin_reverse("admin:cases_case_change", payment.case_id)
        if payment.intake_id:
            return safe_admin_reverse("admin:intakes_intake_change", payment.intake_id)
        if payment.client_id:
            return safe_admin_reverse("admin:clients_client_change", payment.client_id)
        return ""

    def _payment_document_label(self, payment):
        if payment.case_id and payment.case:
            return f"⚖ Судова справа {payment.case.case_code()}"
        if payment.intake_id and payment.intake:
            prefix = "💬 Консультація" if payment.intake.intake_type == "consultation" else "📋 Разова послуга"
            return f"{prefix} {payment.intake.code()}"
        if payment.client_id and payment.client:
            return f"📁 Досьє {payment.client.dossier_number()}"
        return "—"

    def financial_history_panel(self, obj):
        if not obj or not obj.pk:
            return "Збережіть договір."

        payments = list(obj.financial_history_payments(include_court_fee=True))
        if not payments:
            return mark_safe("<p style='color:#6b7280;'>Фінансових записів за цим договором ще немає.</p>")

        rows = []
        for payment in payments:
            url = self._payment_admin_url(payment)
            label = self._payment_document_label(payment)
            document_html = f'<a href="{url}" style="font-weight:700;text-decoration:none;color:#1d4ed8;">{label}</a>' if url else label
            status_html = '<span style="color:#047857;font-weight:700;">✅ Оплачено</span>' if payment.status == "paid" else '<span style="color:#b45309;font-weight:700;">⏳ Не оплачено</span>'
            amount_style = "color:#6b7280;" if payment.payment_type == "court_fee" else "color:#111827;font-weight:700;"
            rows.append(
                "<tr>"
                f"<td>{payment.payment_date}</td>"
                f"<td>{document_html}</td>"
                f"<td>{payment.get_payment_type_display()}</td>"
                f"<td style='text-align:right;{amount_style}'>{money_ua(payment.amount)}</td>"
                f"<td>{status_html}</td>"
                "</tr>"
            )

        html = f"""
        <div style="margin-bottom:14px; display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:10px;">
            <div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:12px;padding:12px;"><div style="color:#475569;font-size:12px;font-weight:700;">Нараховано</div><div style="font-size:20px;font-weight:800;color:#1d4ed8;">{money_ua(obj.total_amount())}</div></div>
            <div style="background:#ecfdf5;border:1px solid #bbf7d0;border-radius:12px;padding:12px;"><div style="color:#475569;font-size:12px;font-weight:700;">Сплачено</div><div style="font-size:20px;font-weight:800;color:#047857;">{money_ua(obj.total_paid())}</div></div>
            <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:12px;padding:12px;"><div style="color:#475569;font-size:12px;font-weight:700;">Борг</div><div style="font-size:20px;font-weight:800;color:#b91c1c;">{money_ua(obj.debt()) if obj.debt() > 0 else '🟢 Оплачено'}</div></div>
            <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:12px;"><div style="color:#475569;font-size:12px;font-weight:700;">Судовий збір / витрати</div><div style="font-size:20px;font-weight:800;color:#475569;">{money_ua(obj.court_fee_total())}</div></div>
        </div>
        <table style="width:100%; border-collapse:collapse; font-size:13px;">
            <thead>
                <tr style="background:#f8fafc;">
                    <th style="padding:9px;border-bottom:1px solid #e5e7eb;text-align:left;">Дата</th>
                    <th style="padding:9px;border-bottom:1px solid #e5e7eb;text-align:left;">Документ</th>
                    <th style="padding:9px;border-bottom:1px solid #e5e7eb;text-align:left;">Призначення</th>
                    <th style="padding:9px;border-bottom:1px solid #e5e7eb;text-align:right;">Сума</th>
                    <th style="padding:9px;border-bottom:1px solid #e5e7eb;text-align:left;">Статус</th>
                </tr>
            </thead>
            <tbody>{''.join(rows)}</tbody>
        </table>
        """
        return mark_safe(html)
    financial_history_panel.short_description = ""

    def create_case_view(self, request, contract_id):
        from cases.models import Case
        contract = Contract.objects.get(pk=contract_id)
        case = Case.objects.create(
            client=contract.client,
            contract=contract,
            subject=contract.note or f"Судова справа за договором №{contract.contract_code()}",
            service_type="full_case",
        )
        self.message_user(request, f"Судову справу створено: {case.case_code()}", messages.SUCCESS)
        return redirect(f"/admin/cases/case/{case.pk}/change/")
