from datetime import datetime, time

from django.db import transaction
from django.utils import timezone

from boards.models import BoardMember
from tasks.models import Notification, Task, TaskReminder


def compute_default_remind_at(due_date: datetime) -> datetime:
    """Return 9:00 AM on the due date's calendar day in the configured timezone."""
    tz = timezone.get_current_timezone()
    local_date = timezone.localtime(due_date, tz).date()
    return timezone.make_aware(datetime.combine(local_date, time(9, 0)), tz)


def sync_task_reminder(task: Task) -> TaskReminder | None:
    """Keep a task's automatic due-date reminder in sync with due_date and completion."""
    if task.is_completed or task.due_date is None:
        TaskReminder.objects.filter(task=task, status="pending").update(status="cancelled")
        return None

    remind_at = compute_default_remind_at(task.due_date)
    if remind_at <= timezone.now():
        TaskReminder.objects.filter(task=task, status="pending").update(status="cancelled")
        return None

    reminder, _ = TaskReminder.objects.update_or_create(
        task=task,
        defaults={
            "remind_at": remind_at,
            "status": "pending",
            "sent_at": None,
        },
    )
    return reminder


@transaction.atomic
def dispatch_due_reminders(now: datetime | None = None) -> int:
    """Atomically claim due pending reminders and create in-app notifications."""
    now = now or timezone.now()
    due_reminders = list(
        TaskReminder.objects.select_for_update(skip_locked=True)
        .select_related("task__column__board")
        .filter(status="pending", remind_at__lte=now)
    )

    notifications_to_create: list[Notification] = []
    sent_count = 0

    for reminder in due_reminders:
        task = reminder.task
        if task.is_completed or task.due_date is None:
            reminder.status = "cancelled"
            reminder.save(update_fields=["status", "updated_at"])
            continue

        board = task.column.board
        editor_ids = list(
            BoardMember.objects.filter(board=board, role="editor").values_list("user_id", flat=True)
        )
        recipient_ids = {board.user_id, *editor_ids}

        msg = f'Task "{task.title}" is due today'
        for uid in recipient_ids:
            notifications_to_create.append(
                Notification(
                    user_id=uid,
                    task=task,
                    board=board,
                    message=msg,
                )
            )

        reminder.status = "sent"
        reminder.sent_at = now
        reminder.save(update_fields=["status", "sent_at", "updated_at"])
        sent_count += 1

    if notifications_to_create:
        Notification.objects.bulk_create(notifications_to_create)

    return sent_count
