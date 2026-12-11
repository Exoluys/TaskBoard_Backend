from boards.models import Board, BoardMember
from tasks.models import Notification, Task


def notify_board_members(
    board: Board,
    task: Task,
    actor,
    notification_type: str,
    message: str,
) -> list[Notification]:
    """Create in-app notifications for board owner and editors, excluding actor and viewers."""
    editor_ids = list(
        BoardMember.objects.filter(board=board, role="editor").values_list("user_id", flat=True)
    )
    recipient_ids = {board.user_id, *editor_ids}
    if actor is not None:
        recipient_ids.discard(actor.id)

    if not recipient_ids:
        return []

    notifications = [
        Notification(
            user_id=uid,
            actor=actor,
            task=task,
            board=board,
            notification_type=notification_type,
            message=message[:255],
        )
        for uid in recipient_ids
    ]
    return Notification.objects.bulk_create(notifications)
