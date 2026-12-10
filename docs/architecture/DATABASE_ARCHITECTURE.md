# Database Architecture

> **Purpose:** Document the PostgreSQL + Django ORM data layer, locking strategy, and indexing.

---

## 1. Engine & Configuration

- Configured in `taskboard_backend/backend/settings.py` via `dj_database_url.config(default=config('DATABASE_URL'))`.
- Local `.env` points to `postgresql://postgres:...@localhost:5432/taskboard_db`.
- An unused `db.sqlite3` file exists in `taskboard_backend/` (legacy artifact).

---

## 2. Concurrency & Locking Strategy

Ordered items (`Column.position` per `Board`, `Task.position` per `Column`) use contiguous zero-based integer positions (`0, 1, 2, ...`).
- **Row Locking:** Every write operation on `Board`, `Column`, `Task`, or `BoardMember` (except `BoardListCreateApi.perform_create` and `BoardDetailApi.perform_destroy`) acquires a PostgreSQL row lock on the parent `Board` via `lock_and_bump_board()` (`Board.objects.select_for_update().get(id=board_id)`).
- **Deadlock Prevention:** Cross-board moves in `TaskMoveApi.update()` lock boards in deterministic ascending ID order (`sorted([source_board_id, dest_board_id])`).
- **Bulk Position Shifts:** `ColumnMoveApi`, `TaskMoveApi`, and `TaskDetailApi.perform_destroy` shift sibling positions atomically inside the transaction using `F("position") + 1` / `F("position") - 1`.

---

## 3. Structural Gaps (Recommendations)

- **No DB-level uniqueness on positions:** Neither `(board, position)` on `Column` nor `(column, position)` on `Task` has a `UniqueConstraint`, so integrity relies strictly on `lock_and_bump_board()`.
- **No user attribution on `Task`:** `Task` lacks `created_by` and `assignee` FKs.
- **No collaboration tables:** Comments, attachments, labels, subtasks, activity logs, notifications, and invitations do not exist yet. See [../database/DATABASE_SCHEMA.md](../database/DATABASE_SCHEMA.md).
