# Authorization & Permissions Architecture

> **Purpose:** Document Kanly's role-based access control (RBAC) model and verified authorization gaps.

---

## 1. Role Model (`boards/permissions.py`)

Kanly defines three effective roles per `Board`:
- **`owner`:** `board.user_id == user.id` (creator/owner of the `Board` record).
- **`editor`:** `BoardMember(board=board, user=user, role="editor")`.
- **`viewer`:** `BoardMember(board=board, user=user, role="viewer")`.

Helper functions in `boards/permissions.py`:
- `get_user_board_role(user, board)` -> `"owner" | "editor" | "viewer" | None` (uses `_user_memberships` prefetch if present).
- `can_view_board(user, board)` -> `role is not None` (`owner`, `editor`, `viewer`).
- `can_edit_board(user, board)` -> `role in ("owner", "editor")`.
- `can_manage_board(user, board)` -> `role == "owner"`.
- `accessible_boards_qs(user)` -> `Board.objects.filter(Q(user=user) | Q(members__user=user)).distinct()`.

---

## 2. DRF Permission Classes

- **`IsBoardOwnerOrReadOnly`:** Allows `SAFE_METHODS` (`GET`, `HEAD`, `OPTIONS`) for `can_view_board`; restricts writes (`PATCH`, `PUT`, `DELETE`) to `can_manage_board` (owner only). Used by `BoardDetailApi` and `BoardDetailSpecificApi`.
- **`CanEditBoardContentOrReadOnly`:** Allows `SAFE_METHODS` for `can_view_board`; restricts writes to `can_edit_board` (`owner` or `editor`). Used by `ColumnDetailApi`, `ColumnDetailSpecificApi`, `ColumnMoveApi`, `TaskDetailApi`, and `TaskMoveApi`.
- **Member Management (`BoardMemberApi`, `BoardMemberDetailApi`):** Enforces `can_manage_board` (owner only) for all methods including `GET`.

---

## 3. Verified Authorization Gaps (Critical)

1. **`TaskDetailApi` (`PATCH /api/tasks/<pk>/`):** `TaskSerializer` (`tasks/task_serializers.py`) has `fields = "__all__"` and does **not** include `"column"` in `read_only_fields`. `perform_update()` only checks permissions on `serializer.instance.column.board_id`. An editor can `PATCH` `{"column": <foreign_column_id>}` to move a task into another user's board without permission.
2. **`ColumnDetailApi` (`PATCH /api/columns/<pk>/`):** `ColumnSerializer` (`columns/column_seralizers.py`) has `fields = "__all__"` and does **not** include `"board"` or `"position"` in `read_only_fields`, allowing cross-board reassignment or unvalidated position mutation.
