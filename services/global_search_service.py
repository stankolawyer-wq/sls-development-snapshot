from decimal import Decimal

from django.db.models import Q
from django.urls import NoReverseMatch, reverse

from calendar_events.models import CalendarEvent
from cases.models import Case
from client_documents.models import ClientDocument
from clients.models import Client
from contracts.models import Contract
from documents.models import Document
from hearings.models import Hearing
from intakes.models import Intake
from payments.models import Payment
from tasks.models import Task


class GlobalSearchService:
    """SLS Enterprise Global Search.

    Єдиний сервіс пошуку по ключових сутностях SLS. Не змінює моделі,
    не створює міграцій і працює без небезпечних lookup по числових полях.
    """

    DEFAULT_LIMIT_PER_GROUP = 8

    @staticmethod
    def _safe_reverse(name, args=None, kwargs=None):
        try:
            return reverse(name, args=args or [], kwargs=kwargs or {})
        except (NoReverseMatch, TypeError, ValueError):
            return ""

    @staticmethod
    def _admin_url(app_model_name, pk):
        if not pk:
            return ""
        return GlobalSearchService._safe_reverse(f"admin:{app_model_name}_change", args=[pk])

    @staticmethod
    def _client_360_url(client_id):
        return GlobalSearchService._safe_reverse("admin:client-360", args=[client_id]) if client_id else ""

    @staticmethod
    def _digits(value):
        return "".join(ch for ch in (value or "") if ch.isdigit())

    @staticmethod
    def _as_int(value):
        digits = GlobalSearchService._digits(value)
        if not digits:
            return None
        try:
            return int(digits)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _text(value, fallback="—"):
        try:
            value = value() if callable(value) else value
        except Exception:
            value = None
        return str(value).strip() if value else fallback


    @staticmethod
    def _client_name(client):
        if not client:
            return "—"
        try:
            return client.subject_name() or str(client)
        except Exception:
            return str(client)

    @staticmethod
    def _case_label(case):
        if not case:
            return "—"
        try:
            return case.court_case_number or case.case_code() or str(case)
        except Exception:
            return str(case)

    @staticmethod
    def _case_party(case):
        if not case:
            return "—"
        try:
            return case.subject_display_name() or str(case)
        except Exception:
            return str(case)

    @staticmethod
    def _snippet(*parts):
        return " · ".join(str(part).strip() for part in parts if part not in (None, "", "—")) or "—"

    @staticmethod
    def _result(group, icon, title, subtitle, url, badge="", meta=""):
        return {
            "group": group,
            "icon": icon,
            "title": title or "—",
            "subtitle": subtitle or "—",
            "url": url or "",
            "badge": badge or "",
            "meta": meta or "",
        }

    @staticmethod
    def search_clients(query, limit):
        q = query.strip()
        n = GlobalSearchService._as_int(q)
        filters = (
            Q(last_name__icontains=q) |
            Q(first_name__icontains=q) |
            Q(middle_name__icontains=q) |
            Q(phone__icontains=q) |
            Q(phone_extra__icontains=q) |
            Q(email__icontains=q) |
            Q(tax_number__icontains=q) |
            Q(passport__icontains=q) |
            Q(company_name__icontains=q) |
            Q(company_edrpou__icontains=q) |
            Q(company_address__icontains=q) |
            Q(company_representative_last_name__icontains=q) |
            Q(company_representative_first_name__icontains=q) |
            Q(note__icontains=q)
        )
        if n is not None:
            filters |= Q(client_number=n) | Q(client_year=n)

        rows = []
        for client in Client.objects.filter(filters).order_by("-created_at")[:limit]:
            rows.append(GlobalSearchService._result(
                "Досьє",
                "👥",
                GlobalSearchService._text(client.subject_name),
                GlobalSearchService._snippet(client.phone, client.email, client.company_edrpou or client.tax_number),
                GlobalSearchService._client_360_url(client.pk) or GlobalSearchService._admin_url("clients_client", client.pk),
                badge=GlobalSearchService._text(client.dossier_number, "Досьє"),
                meta=client.get_client_type_display() if hasattr(client, "get_client_type_display") else "",
            ))
        return rows

    @staticmethod
    def search_intakes(query, limit):
        q = query.strip()
        n = GlobalSearchService._as_int(q)
        filters = (
            Q(last_name__icontains=q) |
            Q(first_name__icontains=q) |
            Q(middle_name__icontains=q) |
            Q(phone__icontains=q) |
            Q(email__icontains=q) |
            Q(company_name__icontains=q) |
            Q(company_edrpou__icontains=q) |
            Q(title__icontains=q) |
            Q(description__icontains=q) |
            Q(note__icontains=q) |
            Q(client__last_name__icontains=q) |
            Q(client__first_name__icontains=q) |
            Q(client__middle_name__icontains=q) |
            Q(client__company_name__icontains=q) |
            Q(client__company_edrpou__icontains=q)
        )
        if n is not None:
            filters |= Q(intake_number=n) | Q(intake_year=n) | Q(consultation_number=n) | Q(service_number=n)

        rows = []
        for intake in Intake.objects.select_related("client").filter(filters).order_by("-created_at")[:limit]:
            rows.append(GlobalSearchService._result(
                "Звернення / послуги",
                "📥",
                GlobalSearchService._text(intake.code),
                GlobalSearchService._snippet(GlobalSearchService._text(intake.person_full_name), intake.title, intake.phone),
                GlobalSearchService._admin_url("intakes_intake", intake.pk),
                badge=intake.get_intake_type_display() if hasattr(intake, "get_intake_type_display") else "",
                meta=intake.get_status_display() if hasattr(intake, "get_status_display") else "",
            ))
        return rows

    @staticmethod
    def search_contracts(query, limit):
        q = query.strip()
        n = GlobalSearchService._as_int(q)
        filters = (
            Q(note__icontains=q) |
            Q(client__last_name__icontains=q) |
            Q(client__first_name__icontains=q) |
            Q(client__middle_name__icontains=q) |
            Q(client__phone__icontains=q) |
            Q(client__company_name__icontains=q) |
            Q(client__company_edrpou__icontains=q)
        )
        if n is not None:
            filters |= Q(contract_number=n) | Q(contract_year=n) | Q(contract_sequence=n) | Q(client__client_number=n)

        rows = []
        for contract in Contract.objects.select_related("client").filter(filters).order_by("-created_at")[:limit]:
            rows.append(GlobalSearchService._result(
                "Договори",
                "📑",
                GlobalSearchService._text(contract.contract_code),
                GlobalSearchService._snippet(GlobalSearchService._text(contract.client.subject_name if contract.client else None), contract.note),
                GlobalSearchService._admin_url("contracts_contract", contract.pk),
                badge=contract.get_status_display() if hasattr(contract, "get_status_display") else "",
                meta=str(contract.contract_date) if contract.contract_date else "",
            ))
        return rows

    @staticmethod
    def search_cases(query, limit):
        q = query.strip()
        n = GlobalSearchService._as_int(q)
        filters = (
            Q(court_case_number__icontains=q) |
            Q(subject__icontains=q) |
            Q(court_name__icontains=q) |
            Q(judge_name__icontains=q) |
            Q(lawyer__icontains=q) |
            Q(note__icontains=q) |
            Q(enforcement_number__icontains=q) |
            Q(client__last_name__icontains=q) |
            Q(client__first_name__icontains=q) |
            Q(client__middle_name__icontains=q) |
            Q(client__company_name__icontains=q) |
            Q(client__company_edrpou__icontains=q) |
            Q(intake__last_name__icontains=q) |
            Q(intake__first_name__icontains=q) |
            Q(intake__middle_name__icontains=q) |
            Q(intake__company_name__icontains=q) |
            Q(intake__company_edrpou__icontains=q)
        )
        if n is not None:
            filters |= Q(case_number=n) | Q(case_sequence=n) | Q(client__client_number=n)

        rows = []
        for case in Case.objects.select_related("client", "intake", "contract").filter(filters).order_by("-created_at")[:limit]:
            rows.append(GlobalSearchService._result(
                "Судові справи",
                "⚖",
                f"Судова справа {GlobalSearchService._text(case.case_code)}",
                GlobalSearchService._snippet(case.court_case_number, GlobalSearchService._text(case.subject_display_name), case.subject, case.court_name),
                GlobalSearchService._admin_url("cases_case", case.pk),
                badge=case.get_stage_display() if hasattr(case, "get_stage_display") else "",
                meta=case.get_archive_status_display() if hasattr(case, "get_archive_status_display") else "",
            ))
        return rows

    @staticmethod
    def search_payments(query, limit):
        q = query.strip()
        amount_filter = Q()
        try:
            amount_filter = Q(amount=Decimal(q.replace(" ", "").replace(",", ".")))
        except Exception:
            pass
        filters = (
            amount_filter |
            Q(note__icontains=q) |
            Q(client__last_name__icontains=q) |
            Q(client__first_name__icontains=q) |
            Q(client__middle_name__icontains=q) |
            Q(client__phone__icontains=q) |
            Q(client__company_name__icontains=q) |
            Q(client__company_edrpou__icontains=q) |
            Q(case__court_case_number__icontains=q) |
            Q(case__subject__icontains=q) |
            Q(intake__last_name__icontains=q) |
            Q(intake__first_name__icontains=q) |
            Q(intake__middle_name__icontains=q)
        )
        rows = []
        for payment in Payment.objects.select_related("client", "case", "case__client", "intake", "intake__client").filter(filters).order_by("-payment_date", "-id")[:limit]:
            rows.append(GlobalSearchService._result(
                "Платежі",
                "💰",
                f"{payment.amount} грн · {payment.get_status_display()}",
                GlobalSearchService._snippet(payment.related_party_name(), payment.get_payment_type_display(), payment.related_object_label()),
                payment.admin_change_url(),
                badge=str(payment.payment_date),
                meta=payment.get_payment_type_display(),
            ))
        return rows

    @staticmethod
    def search_documents(query, limit):
        q = query.strip()
        rows = []
        case_filters = (
            Q(title__icontains=q) |
            Q(document_number__icontains=q) |
            Q(author__icontains=q) |
            Q(note__icontains=q) |
            Q(case__court_case_number__icontains=q) |
            Q(case__subject__icontains=q) |
            Q(case__client__last_name__icontains=q) |
            Q(case__client__first_name__icontains=q) |
            Q(case__client__middle_name__icontains=q) |
            Q(case__client__company_name__icontains=q) |
            Q(case__client__company_edrpou__icontains=q)
        )
        for document in Document.objects.select_related("case", "case__client").filter(case_filters).order_by("-created_at")[:limit]:
            rows.append(GlobalSearchService._result(
                "Документи справ",
                "📄",
                document.title,
                GlobalSearchService._snippet(document.get_document_type_display(), GlobalSearchService._text(document.case.case_code if document.case else None), document.case.subject if document.case else ""),
                GlobalSearchService._admin_url("documents_document", document.pk),
                badge=document.get_document_type_display() if hasattr(document, "get_document_type_display") else "",
                meta=str(document.document_date or document.created_at.date()),
            ))

        client_filters = (
            Q(title__icontains=q) |
            Q(note__icontains=q) |
            Q(client__last_name__icontains=q) |
            Q(client__first_name__icontains=q) |
            Q(client__middle_name__icontains=q) |
            Q(client__company_name__icontains=q) |
            Q(client__company_edrpou__icontains=q) |
            Q(client__phone__icontains=q)
        )
        for document in ClientDocument.objects.select_related("client").filter(client_filters).order_by("-created_at")[:limit]:
            rows.append(GlobalSearchService._result(
                "Документи досьє",
                "📎",
                document.title,
                GlobalSearchService._snippet(document.get_document_type_display(), GlobalSearchService._client_name(document.client)),
                GlobalSearchService._admin_url("client_documents_clientdocument", document.pk),
                badge=document.get_document_type_display() if hasattr(document, "get_document_type_display") else "",
                meta=str(document.document_date or document.created_at.date()),
            ))
        return rows[:limit]

    @staticmethod
    def search_hearings(query, limit):
        q = query.strip()
        filters = (
            Q(court_name__icontains=q) |
            Q(judge_name__icontains=q) |
            Q(courtroom__icontains=q) |
            Q(note__icontains=q) |
            Q(case__court_case_number__icontains=q) |
            Q(case__subject__icontains=q) |
            Q(case__client__last_name__icontains=q) |
            Q(case__client__first_name__icontains=q) |
            Q(case__client__middle_name__icontains=q) |
            Q(case__client__company_name__icontains=q) |
            Q(case__client__company_edrpou__icontains=q)
        )
        rows = []
        for hearing in Hearing.objects.select_related("case", "case__client").filter(filters).order_by("-hearing_date", "-hearing_time")[:limit]:
            rows.append(GlobalSearchService._result(
                "Судові засідання",
                "⚖️",
                f"{hearing.hearing_date} {hearing.hearing_time or ''}".strip(),
                GlobalSearchService._snippet(GlobalSearchService._case_label(hearing.case), hearing.court_name or (hearing.case.court_name if hearing.case else ""), hearing.judge_name),
                GlobalSearchService._admin_url("hearings_hearing", hearing.pk),
                badge=hearing.get_result_display() if hasattr(hearing, "get_result_display") else "",
                meta=GlobalSearchService._case_party(hearing.case),
            ))
        return rows

    @staticmethod
    def search_tasks(query, limit):
        q = query.strip()
        filters = (
            Q(title__icontains=q) |
            Q(description__icontains=q) |
            Q(lawyer__icontains=q) |
            Q(client__last_name__icontains=q) |
            Q(client__first_name__icontains=q) |
            Q(client__middle_name__icontains=q) |
            Q(client__company_name__icontains=q) |
            Q(client__company_edrpou__icontains=q) |
            Q(case__court_case_number__icontains=q) |
            Q(case__subject__icontains=q) |
            Q(intake__last_name__icontains=q) |
            Q(intake__first_name__icontains=q) |
            Q(intake__middle_name__icontains=q)
        )
        rows = []
        for task in Task.objects.select_related("client", "case", "intake").filter(filters).order_by("status", "deadline", "-created_at")[:limit]:
            rows.append(GlobalSearchService._result(
                "Завдання",
                "✅",
                task.title,
                GlobalSearchService._snippet(task.related_subject() if hasattr(task, "related_subject") else "", task.description),
                GlobalSearchService._admin_url("tasks_task", task.pk),
                badge=task.get_status_display() if hasattr(task, "get_status_display") else "",
                meta=str(task.deadline or ""),
            ))
        return rows

    @staticmethod
    def search_calendar_events(query, limit):
        q = query.strip()
        filters = (
            Q(title__icontains=q) |
            Q(description__icontains=q) |
            Q(client__last_name__icontains=q) |
            Q(client__first_name__icontains=q) |
            Q(client__middle_name__icontains=q) |
            Q(client__company_name__icontains=q) |
            Q(client__company_edrpou__icontains=q) |
            Q(case__court_case_number__icontains=q) |
            Q(case__subject__icontains=q)
        )
        rows = []
        for event in CalendarEvent.objects.select_related("client", "case", "case__client").filter(filters).order_by("-event_date", "-event_time")[:limit]:
            rows.append(GlobalSearchService._result(
                "Календар",
                "📅",
                event.title,
                GlobalSearchService._snippet(event.event_date, event.party_name() if hasattr(event, "party_name") else "", event.court_name_display() if hasattr(event, "court_name_display") else ""),
                event.admin_change_url() if hasattr(event, "admin_change_url") else GlobalSearchService._admin_url("calendar_events_calendarevent", event.pk),
                badge=event.get_event_type_display() if hasattr(event, "get_event_type_display") else "",
                meta=event.get_status_display() if hasattr(event, "get_status_display") else "",
            ))
        return rows

    @staticmethod
    def search(query, limit_per_group=None):
        query = (query or "").strip()
        limit = limit_per_group or GlobalSearchService.DEFAULT_LIMIT_PER_GROUP
        if len(query) < 2:
            return {
                "query": query,
                "total": 0,
                "groups": [],
                "flat": [],
                "message": "Введіть щонайменше 2 символи для пошуку.",
            }

        groups_config = [
            ("Досьє", GlobalSearchService.search_clients),
            ("Звернення / послуги", GlobalSearchService.search_intakes),
            ("Договори", GlobalSearchService.search_contracts),
            ("Судові справи", GlobalSearchService.search_cases),
            ("Платежі", GlobalSearchService.search_payments),
            ("Документи", GlobalSearchService.search_documents),
            ("Судові засідання", GlobalSearchService.search_hearings),
            ("Завдання", GlobalSearchService.search_tasks),
            ("Календар", GlobalSearchService.search_calendar_events),
        ]

        groups = []
        flat = []
        for label, handler in groups_config:
            try:
                results = handler(query, limit)
            except Exception as error:
                results = [GlobalSearchService._result(label, "⚠", "Помилка пошуку в розділі", str(error), "")]
            if results:
                groups.append({"label": label, "count": len(results), "results": results})
                flat.extend(results)

        return {
            "query": query,
            "total": len(flat),
            "groups": groups,
            "flat": flat,
            "message": "" if flat else "Нічого не знайдено.",
        }
