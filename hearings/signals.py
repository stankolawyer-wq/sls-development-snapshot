from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from hearings.models import Hearing
from services.calendar_service import CalendarService


@receiver(post_save, sender=Hearing)
def create_or_update_hearing_event(sender, instance, created, **kwargs):
    CalendarService.sync_hearing(instance)


@receiver(post_delete, sender=Hearing)
def delete_hearing_event(sender, instance, **kwargs):
    CalendarService.delete_event("hearings", instance.id)
