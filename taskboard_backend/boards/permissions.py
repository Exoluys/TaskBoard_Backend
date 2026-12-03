from django.db.models import Q
from rest_framework.permissions import BasePermission, SAFE_METHODS

from boards.models import Board, BoardMember


def get_user_board_role(user, board: Board) -> str | None:
    """Return 'owner', 'editor', 'viewer', or None for an unauthenticated/unrelated user."""
    if not user or not user.is_authenticated:
        return None
    if board.user_id == user.id:
        return "owner"

    prefetched = getattr(board, "_user_memberships", None)
    if prefetched is not None:
        return prefetched[0].role if prefetched else None

    return (
        BoardMember.objects.filter(board=board, user=user)
        .values_list("role", flat=True)
        .first()
    )


def can_view_board(user, board: Board) -> bool:
    return get_user_board_role(user, board) is not None


def can_edit_board(user, board: Board) -> bool:
    return get_user_board_role(user, board) in ("owner", "editor")


def can_manage_board(user, board: Board) -> bool:
    return get_user_board_role(user, board) == "owner"


def accessible_boards_qs(user):
    """Boards owned by user or where user is a BoardMember."""
    return Board.objects.filter(Q(user=user) | Q(members__user=user)).distinct()


def _extract_board(obj) -> Board:
    if isinstance(obj, Board):
        return obj
    if hasattr(obj, "board"):
        return obj.board
    if hasattr(obj, "column"):
        return obj.column.board
    raise AttributeError(f"Cannot resolve board from {type(obj).__name__}")


class IsBoardOwnerOrReadOnly(BasePermission):
    """Allow any board viewer to read; restrict board updates/deletes to the owner."""

    def has_object_permission(self, request, view, obj) -> bool:
        board = _extract_board(obj)
        if request.method in SAFE_METHODS:
            return can_view_board(request.user, board)
        return can_manage_board(request.user, board)


class CanEditBoardContentOrReadOnly(BasePermission):
    """Allow owner/editor/viewer to read columns & tasks; restrict writes to owner/editor."""

    def has_object_permission(self, request, view, obj) -> bool:
        board = _extract_board(obj)
        if request.method in SAFE_METHODS:
            return can_view_board(request.user, board)
        return can_edit_board(request.user, board)
