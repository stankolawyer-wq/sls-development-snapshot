from datetime import date, datetime, time, timedelta
import calendar
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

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


class DashboardService:
    """SLS Enterprise Dashboard 2.0.

    Єдиний сервіс збору даних для Dashboard. Сервіс не змінює моделі,
    не створює міграцій і підготовлений для наступних спринтів:
    Global Search, Notification Center, Quick Create.
    """

    INCOME_EXCLUDED_TYPES = ["court_fee"]

    @staticmethod
    def _money(value):
        return value if value is not None else Decimal("0.00")

    @staticmethod
    def _sum(queryset, field="amount"):
        return DashboardService._money(queryset.aggregate(total=Sum(field))["total"])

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
        return DashboardService._safe_reverse(f"admin:{app_model_name}_change", args=[pk])

    @staticmethod
    def _client_360_url(client_id):
        return DashboardService._safe_reverse("admin:client-360", args=[client_id]) if client_id else ""

    @staticmethod
    def _pct(part, total):
        try:
            total = Decimal(total or 0)
            part = Decimal(part or 0)
            if total <= 0:
                return 0
            return int(min(100, max(0, (part / total) * 100)))
        except Exception:
            return 0

    @staticmethod
    def _format_money(value):
        value = DashboardService._money(value)
        return f"{value:,.2f}".replace(",", " ")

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
    def _intake_label(intake):
        if not intake:
            return "—"
        try:
            return intake.code() or str(intake)
        except Exception:
            return str(intake)

    @staticmethod
    def _intake_party(intake):
        if not intake:
            return "—"
        try:
            return intake.person_full_name() or str(intake)
        except Exception:
            return str(intake)

    @staticmethod
    def _client_name(client):
        if not client:
            return "—"
        try:
            return client.subject_name() or str(client)
        except Exception:
            return str(client)

    @staticmethod
    def build_attention_items(today, tomorrow, total_debt, overdue_tasks_count, today_hearings_count, today_events_count, unpaid_payments_count):
        items = []

        if overdue_tasks_count:
            items.append({
                "level": "danger",
                "icon": "🔴",
                "title": "Прострочені завдання",
                "value": overdue_tasks_count,
                "subtitle": "Потребують негайної перевірки",
                "url": "/admin/tasks/task/?status__exact=new",
            })

        if today_hearings_count:
            items.append({
                "level": "primary",
                "icon": "⚖",
                "title": "Судові засідання сьогодні",
                "value": today_hearings_count,
                "subtitle": "Перевірити час, суд і матеріали",
                "url": "/admin/hearings/hearing/",
            })

        if today_events_count:
            items.append({
                "level": "info",
                "icon": "📅",
                "title": "Події сьогодні",
                "value": today_events_count,
                "subtitle": "Календарні події та нагадування",
                "url": "/admin/calendar_events/calendarevent/",
            })

        if unpaid_payments_count:
            items.append({
                "level": "warning",
                "icon": "💰",
                "title": "Очікується оплата",
                "value": unpaid_payments_count,
                "subtitle": f"Борг: {DashboardService._format_money(total_debt)} грн",
                "url": "/admin/payments/payment/?status__exact=unpaid",
            })

        tomorrow_events_count = CalendarEvent.objects.filter(event_date=tomorrow, status="active").count()
        if tomorrow_events_count:
            items.append({
                "level": "soft",
                "icon": "🟡",
                "title": "Події завтра",
                "value": tomorrow_events_count,
                "subtitle": "Підготуватися заздалегідь",
                "url": "/admin/calendar_events/calendarevent/",
            })

        return items[:6]

    @staticmethod
    def _normalize_activity_datetime(value):
        """
        Перетворює date/datetime у timezone-naive datetime,
        щоб Activity Feed безпечно сортував події незалежно від того,
        чи дата прийшла з DateField, DateTimeField, aware або naive datetime.
        """
        if value is None:
            return datetime.min

        if isinstance(value, datetime):
            if timezone.is_aware(value):
                return timezone.localtime(value).replace(tzinfo=None)
            return value

        if isinstance(value, date):
            return datetime.combine(value, time.min)

        return datetime.min

    @staticmethod
    def build_activity_feed(limit=14):
        feed = []

        def add(item_date, icon, title, subtitle, url="", kind=""):
            if item_date:
                feed.append({
                    "date": item_date,
                    "icon": icon,
                    "title": title,
                    "subtitle": subtitle,
                    "url": url,
                    "kind": kind,
                })

        for client in Client.objects.order_by("-created_at")[:limit]:
            add(client.created_at, "👤", "Створено досьє", DashboardService._client_name(client), DashboardService._admin_url("clients_client", client.pk), "client")

        for intake in Intake.objects.select_related("client").order_by("-created_at")[:limit]:
            add(intake.created_at, "📥", f"Звернення {DashboardService._intake_label(intake)}", intake.title or DashboardService._intake_party(intake), DashboardService._admin_url("intakes_intake", intake.pk), "intake")

        for case in Case.objects.select_related("client", "intake").order_by("-created_at")[:limit]:
            add(case.created_at, "⚖", f"Судова справа {DashboardService._case_label(case)}", case.subject or DashboardService._case_party(case), DashboardService._admin_url("cases_case", case.pk), "case")

        for payment in Payment.objects.select_related("client", "case", "intake").order_by("-payment_date", "-id")[:limit]:
            add(payment.payment_date, "💰", f"{payment.amount} грн", payment.get_payment_type_display(), payment.admin_change_url(), "payment")

        for document in Document.objects.select_related("case", "case__client").order_by("-created_at")[:limit]:
            add(document.created_at, "📄", document.title or document.get_document_type_display(), DashboardService._case_label(document.case), DashboardService._admin_url("documents_document", document.pk), "document")

        for document in ClientDocument.objects.select_related("client").order_by("-created_at")[:limit]:
            add(document.created_at, "📎", document.title or document.get_document_type_display(), DashboardService._client_name(document.client), DashboardService._admin_url("client_documents_clientdocument", document.pk), "client_document")

        for task in Task.objects.select_related("client", "case", "intake").order_by("-created_at")[:limit]:
            add(task.created_at, "✅", task.title, task.related_subject() or task.source_label(), DashboardService._admin_url("tasks_task", task.pk), "task")

        feed.sort(
            key=lambda item: DashboardService._normalize_activity_datetime(item.get("date")),
            reverse=True,
        )
        return feed[:limit]

    @staticmethod
    def build_case_stage_stats():
        labels = dict(Case.STAGE_CHOICES)
        rows = []
        data = Case.objects.filter(archive_status="active").values("stage").annotate(total=Count("id")).order_by("stage")
        for row in data:
            rows.append({
                "label": labels.get(row["stage"], row["stage"]),
                "count": row["total"],
                "url": f"/admin/cases/case/?stage__exact={row['stage']}",
            })
        return rows

    @staticmethod
    def build_payment_type_stats():
        labels = dict(Payment.PAYMENT_TYPE_CHOICES)
        rows = []
        data = Payment.objects.exclude(payment_type__in=DashboardService.INCOME_EXCLUDED_TYPES).values("payment_type").annotate(total=Sum("amount")).order_by("payment_type")
        for row in data:
            rows.append({
                "label": labels.get(row["payment_type"], row["payment_type"]),
                "amount": DashboardService._money(row["total"]),
                "url": f"/admin/payments/payment/?payment_type__exact={row['payment_type']}",
            })
        return rows

    @staticmethod
    def build_finance_cards(total_charged, total_paid, total_debt, total_expected, paid_today, paid_month, court_fees_month):
        return [
            {"label": "Нараховано", "value": total_charged, "kind": "primary", "url": "/admin/payments/payment/"},
            {"label": "Сплачено", "value": total_paid, "kind": "green", "url": "/admin/payments/payment/?status__exact=paid"},
            {"label": "Борг", "value": total_debt, "kind": "red", "url": "/admin/payments/payment/?status__exact=unpaid"},
            {"label": "Очікується", "value": total_expected, "kind": "amber", "url": "/admin/payments/payment/?status__exact=unpaid"},
            {"label": "Сьогодні", "value": paid_today, "kind": "green", "url": "/admin/payments/payment/?status__exact=paid"},
            {"label": "За місяць", "value": paid_month, "kind": "green", "url": "/admin/payments/payment/?status__exact=paid"},
            {"label": "Судові витрати", "value": court_fees_month, "kind": "muted", "url": "/admin/payments/payment/?payment_type__exact=court_fee"},
        ]


    @staticmethod
    def _month_bounds(year, month):
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)

    @staticmethod
    def _shift_month(source_date, months_back):
        year = source_date.year
        month = source_date.month - months_back
        while month <= 0:
            month += 12
            year -= 1
        return date(year, month, 1)

    @staticmethod
    def build_mini_calendar(today):
        """Міні-календар Dashboard: підсвічує дати подій, засідань і строків."""
        first_day, last_day = DashboardService._month_bounds(today.year, today.month)
        first_weekday = first_day.weekday()  # Monday = 0
        days_in_month = last_day.day

        event_counts = {
            row["event_date"]: row["total"]
            for row in CalendarEvent.objects.filter(
                event_date__gte=first_day,
                event_date__lte=last_day,
                status="active",
            ).values("event_date").annotate(total=Count("id"))
        }
        hearing_counts = {
            row["hearing_date"]: row["total"]
            for row in Hearing.objects.filter(
                hearing_date__gte=first_day,
                hearing_date__lte=last_day,
            ).values("hearing_date").annotate(total=Count("id"))
        }
        task_counts = {
            row["deadline"]: row["total"]
            for row in Task.objects.filter(
                deadline__gte=first_day,
                deadline__lte=last_day,
            ).exclude(status__in=["done", "cancelled"]).values("deadline").annotate(total=Count("id"))
        }

        cells = []
        for _ in range(first_weekday):
            cells.append({"empty": True})

        for day in range(1, days_in_month + 1):
            current = date(today.year, today.month, day)
            hearings = hearing_counts.get(current, 0)
            events = event_counts.get(current, 0)
            tasks = task_counts.get(current, 0)
            total = hearings + events + tasks
            cells.append({
                "empty": False,
                "day": day,
                "date": current,
                "is_today": current == today,
                "has_items": total > 0,
                "hearings": hearings,
                "events": events,
                "tasks": tasks,
                "total": total,
                "url": f"/admin/calendar_events/calendarevent/?event_date__gte={current.isoformat()}&event_date__lte={current.isoformat()}",
            })

        while len(cells) % 7 != 0:
            cells.append({"empty": True})

        weeks = [cells[i:i+7] for i in range(0, len(cells), 7)]
        return {
            "title": today.strftime("%m.%Y"),
            "month_name": today.strftime("%B %Y"),
            "weekdays": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"],
            "weeks": weeks,
        }

    @staticmethod
    def build_monthly_dashboard_stats(today, months=6):
        """Компактні графіки Dashboard без сторонніх JS-бібліотек."""
        rows = []
        max_intakes = 0
        max_paid = Decimal("0.00")
        max_clients = 0

        for offset in range(months - 1, -1, -1):
            month_start = DashboardService._shift_month(today, offset)
            month_first, month_last = DashboardService._month_bounds(month_start.year, month_start.month)
            label = month_first.strftime("%m.%y")
            intakes_count = Intake.objects.filter(date__gte=month_first, date__lte=month_last).count()
            paid_total = DashboardService._sum(Payment.objects.filter(
                status="paid",
                payment_date__gte=month_first,
                payment_date__lte=month_last,
            ).exclude(payment_type__in=DashboardService.INCOME_EXCLUDED_TYPES))
            clients_count = Client.objects.filter(created_at__date__gte=month_first, created_at__date__lte=month_last).count()

            max_intakes = max(max_intakes, intakes_count)
            max_paid = max(max_paid, paid_total)
            max_clients = max(max_clients, clients_count)
            rows.append({
                "label": label,
                "intakes": intakes_count,
                "paid": paid_total,
                "clients": clients_count,
            })

        for row in rows:
            row["intakes_pct"] = DashboardService._pct(row["intakes"], max_intakes)
            row["paid_pct"] = DashboardService._pct(row["paid"], max_paid)
            row["clients_pct"] = DashboardService._pct(row["clients"], max_clients)

        return rows

    @staticmethod
    def build_context():
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)
        next_7_days = today + timedelta(days=7)
        month_start = today.replace(day=1)

        income_payments = Payment.objects.exclude(payment_type__in=DashboardService.INCOME_EXCLUDED_TYPES)
        paid_income = income_payments.filter(status="paid")
        unpaid_income = income_payments.filter(status="unpaid")

        total_charged = DashboardService._sum(income_payments)
        total_paid = DashboardService._sum(paid_income)
        total_expected = DashboardService._sum(unpaid_income)
        total_debt = max(total_charged - total_paid, Decimal("0.00"))
        overpayment = max(total_paid - total_charged, Decimal("0.00"))
        paid_today = DashboardService._sum(paid_income.filter(payment_date=today))
        paid_month = DashboardService._sum(paid_income.filter(payment_date__gte=month_start, payment_date__lte=today))
        expected_month = DashboardService._sum(unpaid_income.filter(payment_date__gte=month_start, payment_date__lte=today))
        court_fees_month = DashboardService._sum(Payment.objects.filter(payment_type="court_fee", payment_date__gte=month_start, payment_date__lte=today))

        today_tasks = Task.objects.filter(deadline=today).exclude(status__in=["done", "cancelled"])
        overdue_tasks = Task.objects.filter(deadline__lt=today).exclude(status__in=["done", "cancelled"])
        today_events = CalendarEvent.objects.filter(event_date=today, status="active").select_related("client", "case", "case__client", "case__intake").order_by("event_time", "title")
        upcoming_events = CalendarEvent.objects.filter(event_date__gt=today, event_date__lte=next_7_days, status="active").select_related("client", "case", "case__client", "case__intake").order_by("event_date", "event_time")[:12]
        today_hearings = Hearing.objects.filter(hearing_date=today).select_related("case", "case__client", "case__intake")
        next_hearings = Hearing.objects.filter(hearing_date__gte=today).select_related("case", "case__client", "case__intake").order_by("hearing_date", "hearing_time")[:8]
        recent_payments = Payment.objects.select_related("client", "case", "case__client", "case__intake", "intake", "intake__client").order_by("-payment_date", "-id")[:12]
        last_tasks = Task.objects.select_related("client", "case", "intake").order_by("status", "deadline", "deadline_time", "-created_at")[:10]
        upcoming_tasks = Task.objects.filter(deadline__gt=today, deadline__lte=next_7_days).exclude(status__in=["done", "cancelled"]).select_related("client", "case", "intake").order_by("deadline", "deadline_time")[:10]
        hot_cases = Case.objects.filter(archive_status="active").select_related("client", "intake", "contract").order_by("stage", "-created_at")[:8]
        latest_documents = Document.objects.select_related("case", "case__client").order_by("-created_at")[:8]

        active_cases_count = Case.objects.filter(archive_status="active").count()
        new_intakes_count = Intake.objects.filter(status="new").count()
        unpaid_payments_count = unpaid_income.count()

        return {
            "today": today,
            "tomorrow": tomorrow,
            "system_name": "SLS – Stanko Legal System",
            "system_version": "Enterprise Sprint 5.2.1 · Dashboard Enterprise PRO",
            "clients_count": Client.objects.count(),
            "contracts_count": Contract.objects.count(),
            "active_cases_count": active_cases_count,
            "completed_cases_count": Case.objects.filter(archive_status__in=["completed", "archive"]).count(),
            "new_intakes_count": new_intakes_count,
            "consultations_count": Intake.objects.filter(intake_type="consultation").count(),
            "single_services_count": Intake.objects.filter(intake_type="single_service").count(),
            "documents_count": Document.objects.count() + ClientDocument.objects.count(),
            "tasks_open_count": Task.objects.exclude(status__in=["done", "cancelled"]).count(),
            "total_contracts": total_charged,
            "total_charged": total_charged,
            "total_paid": total_paid,
            "total_debt": total_debt,
            "total_expected": total_expected,
            "overpayment": overpayment,
            "paid_today": paid_today,
            "paid_month": paid_month,
            "expected_month": expected_month,
            "court_fees_month": court_fees_month,
            "finance_paid_pct": DashboardService._pct(total_paid, total_charged),
            "finance_debt_pct": DashboardService._pct(total_debt, total_charged),
            "finance_cards": DashboardService.build_finance_cards(total_charged, total_paid, total_debt, total_expected, paid_today, paid_month, court_fees_month),
            "dashboard_focus": {
                "hearings": today_hearings.count(),
                "events": today_events.count(),
                "tasks": today_tasks.count(),
                "overdue": overdue_tasks.count(),
                "debt": total_debt,
            },
            "recent_payments": recent_payments,
            "today_hearings_count": today_hearings.count(),
            "upcoming_hearings_count": next_hearings.count() if hasattr(next_hearings, "count") else len(next_hearings),
            "today_tasks_count": today_tasks.count(),
            "overdue_tasks_count": overdue_tasks.count(),
            "today_events_count": today_events.count(),
            "unpaid_payments_count": unpaid_payments_count,
            "today_hearings": today_hearings,
            "today_tasks": today_tasks.select_related("client", "case", "intake"),
            "overdue_tasks": overdue_tasks.select_related("client", "case", "intake")[:10],
            "upcoming_tasks": upcoming_tasks,
            "today_events": today_events,
            "upcoming_events": upcoming_events,
            "last_clients": Client.objects.order_by("-created_at")[:6],
            "last_intakes": Intake.objects.select_related("client").order_by("-created_at")[:8],
            "next_hearings": next_hearings,
            "last_tasks": last_tasks,
            "hot_cases": hot_cases,
            "latest_documents": latest_documents,
            "activity_feed": DashboardService.build_activity_feed(),
            "attention_items": DashboardService.build_attention_items(today, tomorrow, total_debt, overdue_tasks.count(), today_hearings.count(), today_events.count(), unpaid_payments_count),
            "case_stage_stats": DashboardService.build_case_stage_stats(),
            "payment_type_stats": DashboardService.build_payment_type_stats(),
            "mini_calendar": DashboardService.build_mini_calendar(today),
            "monthly_dashboard_stats": DashboardService.build_monthly_dashboard_stats(today),
        }
