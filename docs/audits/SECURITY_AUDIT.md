# Security Audit

> **Purpose:** Document verified security vulnerabilities and hardening priorities.

---

## 1. Critical / High Findings
1. **Cross-Board Task Move via `PATCH /api/tasks/<pk>/`** (`tasks/task_serializers.py`, `tasks/views.py`):
   - `TaskSerializer` uses `fields = "__all__"` with `column` writable. `TaskDetailApi.perform_update` only checks `CanEditBoardContentOrReadOnly` on the *current* board, allowing an editor to move a task into any column of any other user's board.
2. **Cross-Board Column Reassignment via `PATCH /api/columns/<pk>/`** (`columns/column_seralizers.py`, `columns/views.py`):
   - `ColumnSerializer` leaves `board` and `position` writable, allowing an editor to move a column to another board or corrupt ordering.

## 2. Medium Findings
3. **WebSocket Token in Query String** (`boards/ws_auth.py`, `useBoardRealtime.ts`):
   - Passing Knox tokens as `?token=<key>` can leak bearer tokens in HTTP server/proxy logs.
4. **Optional Optimistic Locking** (`boards/realtime.py`):
   - `extract_expected_revision()` returns `None` when omitted, bypassing `409 Conflict` checks; `BoardDetailApi.perform_destroy` ignores `expected_revision`.
5. **Default Development Fallbacks in `settings.py`**:
   - Fallback `SECRET_KEY` and `DEBUG=True` must be overridden in production via environment variables.
