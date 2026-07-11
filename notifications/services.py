from django.utils import timezone
from telegram_bot import send_telegram_message
from .models import NotificationLog


def notify(title, message, related_object=""):
    log = NotificationLog.objects.create(
        title=title,
        message=message,
        channel="telegram",
        status="pending",
        related_object=related_object,
    )

    sent = send_telegram_message(message)

    if sent:
        log.status = "sent"
        log.sent_at = timezone.now()
    else:
        log.status = "failed"
        log.error_message = "Telegram send failed"

    log.save()
    return log