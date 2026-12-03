import uuid

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import APIException

from boards.models import Board


class StaleBoardRevisionError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "stale_revision"
    default_detail = "Board has been updated by another user."


def board_group_name(board_id: int) -> str:
    return f"board_{board_id}"


def user_board_group_name(board_id: int, user_id: int) -> str:
    return f"board_{board_id}_user_{user_id}"


def lock_and_bump_board(board_id: int, expected_revision: int | None = None) -> Board:
    """Lock the board row inside a transaction, verify revision if provided, and bump revision."""
    board = Board.objects.select_for_update().get(id=board_id)
    if expected_revision is not None and int(expected_revision) != board.revision:
        raise StaleBoardRevisionError(
            detail={
                "detail": "Board has been updated by another user. Latest state fetched.",
                "code": "stale_revision",
                "current_revision": board.revision,
            }
        )
    board.revision += 1
    board.save(update_fields=["revision", "updated_at"])
    return board


def extract_expected_revision(request) -> int | None:
    raw = None
    if hasattr(request, "data") and isinstance(request.data, dict):
        raw = request.data.get("expected_revision")
    if raw is None and hasattr(request, "headers"):
        raw = request.headers.get("X-Board-Revision")
    if raw is None or raw == "":
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def publish_board_event(
    *,
    board_id: int,
    event_type: str,
    revision: int,
    resource_id: int | None = None,
    actor_id: int | None = None,
    data: dict | None = None,
) -> None:
    """Publish a board event to the board's WebSocket group after DB commit."""
    payload = {
        "event_id": str(uuid.uuid4()),
        "type": event_type,
        "board_id": board_id,
        "revision": revision,
        "resource_id": resource_id,
        "actor_id": actor_id,
        "data": data or {},
    }

    def _send():
        channel_layer = get_channel_layer()
        if channel_layer is None:
            return
        async_to_sync(channel_layer.group_send)(
            board_group_name(board_id),
            {"type": "board.event", "payload": payload},
        )

    transaction.on_commit(_send)


def revoke_user_board_subscription(board_id: int, user_id: int) -> None:
    """Disconnect a removed user from the board's WebSocket group after DB commit."""

    def _send():
        channel_layer = get_channel_layer()
        if channel_layer is None:
            return
        async_to_sync(channel_layer.group_send)(
            user_board_group_name(board_id, user_id),
            {"type": "access.revoked", "board_id": board_id},
        )

    transaction.on_commit(_send)
