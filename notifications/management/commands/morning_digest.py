from django.core.management.base import BaseCommand
from django.utils import timezone

from calendar_events.models import CalendarEvent
from tasks.models import Task
from payments.models import Payment
from notifications.services import notify


class Command(BaseCommand):
    help = "Send morning CRM digest"

    def handle(self, *args, **kwargs):
        today = timezone.localdate()

        today_events = CalendarEvent.objects.filter(
            event_date=today,
            status="active"
        ).order_by("event_time")

        overdue_tasks = Task.objects.filter(
            deadline__lt=today
        ).exclude(status="done")

        today_tasks = Task.objects.filter(
            deadline=today
        ).exclude(status="done")

        unpaid_payments = Payment.objects.exclude(status="paid")

        message = "⚖️ CRM\n\n"
        message += "Доброго ранку.\n\n"
        message += f"📅 Сьогодні: {today.strftime('%d.%m.%Y')}\n\n"
        message += f"⚖️ Подій сьогодні: {today_events.count()}\n"
        message += f"✅ Завдань сьогодні: {today_tasks.count()}\n"
        message += f"⚠️ Прострочених завдань: {overdue_tasks.count()}\n"
        message += f"💰 Неоплачених платежів: {unpaid_payments.count()}\n\n"

        if today_events.exists():
            message += "📌 Події сьогодні:\n"
            for event in today_events:
                time_text = event.event_time.strftime("%H:%M") if event.event_time else "без часу"
                message += f"• {time_text} — {event.title}\n"

        notify(
            title="Ранковий дайджест CRM",
            message=message,
            related_object="morning_digest"
        )

        self.stdout.write(
            self.style.SUCCESS("Ранковий дайджест відправлено")
        )