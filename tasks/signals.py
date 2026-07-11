from django.db.models.signals import post_delete
from django.dispatch import receiver

from tasks.models import Task
from services.calendar_service import CalendarService


@receiver(post_delete, sender=Task)
def delete_task_event(sender, instance, **kwargs):
    CalendarService.delete_event("tasks", instance.id)
