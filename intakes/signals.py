from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from intakes.models import Intake
from services.calendar_service import CalendarService


@receiver(post_save, sender=Intake)
def create_or_update_calendar_event_from_intake(sender, instance, created, **kwargs):
    CalendarService.sync_intake(instance)


@receiver(post_delete, sender=Intake)
def delete_calendar_event_from_intake(sender, instance, **kwargs):
    CalendarService.delete_event("intakes", instance.id)
