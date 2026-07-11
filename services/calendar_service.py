from typing import Optional


class CalendarService:
    """Єдина точка синхронізації SLS з CalendarEvent.

    Усі модулі створюють / оновлюють календарні події через цей сервіс.
    Signals лишаються лише тонкими тригерами, без бізнес-логіки.
    """

    TASK_PRIORITY_MAP = {
        "urgent": "critical",
        "high": "high",
        "medium": "normal",
        "low": "low",
    }

    @staticmethod
    def delete_event(source_app: str, source_id: int) -> None:
        if not source_id:
            return
        from calendar_events.models import CalendarEvent

        CalendarEvent.objects.filter(
            source_app=source_app,
            source_id=source_id,
        ).delete()

    @staticmethod
    def task_priority(priority: Optional[str]) -> str:
        return CalendarService.TASK_PRIORITY_MAP.get(priority or "medium", "normal")

    @staticmethod
    def sync_task(task) -> None:
        if not task.pk:
            return

        if not task.deadline:
            CalendarService.delete_event("tasks", task.pk)
            return

        from calendar_events.models import CalendarEvent

        event_date = task.reminder_date or task.deadline
        description_parts = []

        if task.description:
            description_parts.append(task.description)
        if task.related_code():
            description_parts.append(f"Пов'язано: {task.source_label()}")
        if task.related_subject():
            description_parts.append(f"Особа: {task.related_subject()}")

        CalendarEvent.objects.update_or_create(
            source_app="tasks",
            source_id=task.pk,
            defaults={
                "client": task.client,
                "case": task.case,
                "title": f"Завдання: {task.title}",
                "event_type": "task",
                "event_date": event_date,
                "event_time": task.deadline_time,
                "description": "\n".join(description_parts),
                "priority": CalendarService.task_priority(task.priority),
                "status": "done" if task.status == "done" else "cancelled" if task.status == "cancelled" else "active",
                "remind_7_days": False,
                "remind_3_days": True,
                "remind_1_day": True,
                "remind_today": True,
                "remind_1_hour": bool(task.deadline_time),
            },
        )

    @staticmethod
    def sync_intake(intake) -> None:
        if not intake.pk:
            return

        if intake.intake_type not in ["consultation", "single_service"] or not intake.deadline:
            CalendarService.delete_event("intakes", intake.pk)
            return

        from calendar_events.models import CalendarEvent

        event_type = "consultation" if intake.intake_type == "consultation" else "service"
        title = f"{intake.code()} - {intake.intake_type_display_extended()} - {intake.person_full_name()}"

        description_parts = [
            f"№: {intake.code()}",
            f"Особа: {intake.person_full_name()}",
        ]
        if intake.phone:
            description_parts.append(f"Телефон: {intake.phone}")
        if intake.title:
            description_parts.append(f"Суть: {intake.title}")
        if intake.description:
            description_parts.append(intake.description)
        if intake.result:
            description_parts.append(f"Результат: {intake.get_result_display()}")
        if intake.result_note:
            description_parts.append(f"Примітка щодо результату: {intake.result_note}")

        if intake.result in ["held", "cancelled", "not_held"]:
            event_status = "done" if intake.result == "held" else "cancelled"
        else:
            event_status = "active"

        CalendarEvent.objects.update_or_create(
            source_app="intakes",
            source_id=intake.pk,
            defaults={
                "title": title,
                "event_type": event_type,
                "event_date": intake.deadline,
                "event_time": intake.deadline_time,
                "client": intake.client,
                "case": None,
                "description": "\n".join(description_parts),
                "priority": "normal",
                "status": event_status,
                "remind_7_days": False,
                "remind_3_days": True,
                "remind_1_day": True,
                "remind_today": True,
                "remind_1_hour": bool(intake.deadline_time),
            },
        )

    @staticmethod
    def sync_hearing(hearing) -> None:
        if not hearing.pk:
            return

        if not hearing.hearing_date:
            CalendarService.delete_event("hearings", hearing.pk)
            return

        case = hearing.case
        client = case.client if case and case.client_id else None

        from calendar_events.models import CalendarEvent

        court_case_number = case.court_case_number if case and case.court_case_number else ""
        title = f"Судове засідання №{court_case_number}" if court_case_number else "Судове засідання"

        description_parts = []
        if case:
            description_parts.append(f"SLS: {case.case_code()}")
            description_parts.append(f"Предмет: {case.subject}")
        court = hearing.court_name or (case.court_name if case else "")
        judge = hearing.judge_name or (case.judge_name if case else "")
        if court:
            description_parts.append(f"Суд: {court}")
        if judge:
            description_parts.append(f"Суддя: {judge}")
        if hearing.courtroom:
            description_parts.append(f"Зал: {hearing.courtroom}")
        if hearing.note:
            description_parts.append(f"Примітка: {hearing.note}")

        CalendarEvent.objects.update_or_create(
            source_app="hearings",
            source_id=hearing.pk,
            defaults={
                "client": client,
                "case": case,
                "title": title,
                "event_type": "hearing",
                "event_date": hearing.hearing_date,
                "event_time": hearing.hearing_time,
                "description": "\n".join(description_parts),
                "priority": "high",
                "status": "active",
                "remind_7_days": True,
                "remind_3_days": True,
                "remind_1_day": True,
                "remind_today": True,
                "remind_1_hour": bool(hearing.hearing_time),
            },
        )
