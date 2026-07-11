from datetime import datetime, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from calendar_events.models import CalendarEvent
from notifications.services import notify


class Command(BaseCommand):
    help = "Send CRM Telegram notifications"

    def handle(self, *args, **kwargs):
        today = timezone.localdate()
        now = timezone.localtime()

        events = CalendarEvent.objects.filter(status="active")

        sent_count = 0

        for event in events:
            days_left = (event.event_date - today).days

            if days_left == 7 and event.remind_7_days and not event.sent_7_days:
                self.send_event(event, "Нагадування за 7 днів")
                event.sent_7_days = True
                sent_count += 1

            elif days_left == 3 and event.remind_3_days and not event.sent_3_days:
                self.send_event(event, "Нагадування за 3 дні")
                event.sent_3_days = True
                sent_count += 1

            elif days_left == 1 and event.remind_1_day and not event.sent_1_day:
                self.send_event(event, "Нагадування за 1 день")
                event.sent_1_day = True
                sent_count += 1

            elif days_left == 0 and event.remind_today and not event.sent_today:
                self.send_event(event, "Подія сьогодні")
                event.sent_today = True
                sent_count += 1

            elif (
                days_left == 0
                and event.event_time
                and event.remind_1_hour
                and not event.sent_1_hour
            ):
                event_datetime = timezone.make_aware(
                    datetime.combine(event.event_date, event.event_time)
                )

                if now >= event_datetime - timedelta(hours=1):
                    self.send_event(event, "Нагадування за 1 годину")
                    event.sent_1_hour = True
                    sent_count += 1

            event.save()

        self.stdout.write(
            self.style.SUCCESS(f"Відправлено повідомлень: {sent_count}")
        )

    def send_event(self, event, reminder_title):
        client_name = "-"

        if event.client:
            client_name = f"{event.client.last_name} {event.client.first_name} {event.client.middle_name}".strip()

        case_number = "-"
        court_case_number = "-"
        subject = "-"
        court_name = "-"

        if event.case:
            case_number = f"№{event.case.case_number:04d}"
            court_case_number = event.case.court_case_number or "-"
            subject = event.case.subject or "-"
            court_name = event.case.court_name or "-"

        time_text = event.event_time.strftime("%H:%M") if event.event_time else "час не вказано"

        message = (
            f"⚖️ CRM\n\n"
            f"🔔 {reminder_title}\n\n"
            f"📌 {event.title}\n"
            f"📅 Дата: {event.event_date.strftime('%d.%m.%Y')}\n"
            f"🕘 Час: {time_text}\n\n"
            f"👤 Клієнт: {client_name}\n"
            f"📂 Справа: {case_number}\n"
            f"⚖️ № судової справи: {court_case_number}\n"
            f"📄 Предмет: {subject}\n"
            f"🏛 Суд: {court_name}"
        )

        notify(
            title=reminder_title,
            message=message,
            related_object=f"CalendarEvent:{event.id}"
        )