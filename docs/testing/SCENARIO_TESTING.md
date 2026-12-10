# Scenario Testing

> **Purpose:** Document the multi-user RBAC and real-time scenarios verified in `boards/tests.py` and `boards/test_realtime.py`, plus scenarios needed for upcoming fixes.

---

## 1. Existing Automated Scenarios
- **RBAC (`boards/tests.py`):**
  - Owner, editor, viewer, and stranger visibility on `/api/boards/` and `/api/boards/<id>/details/`.
  - Editor allowed to mutate columns/tasks, blocked (`403`) from board rename/delete and member management.
  - Viewer strictly read-only (`403` on all writes).
  - Member removal immediately revokes API access (`404`).
  - Cross-board `PATCH /api/tasks/<id>/move/` blocked with `403`.
- **Real-Time (`boards/test_realtime.py`):**
  - Scenarios A–E: Live `task.created`, `task.moved`, `task.updated`, `task.deleted`, `column.created`.
  - Scenarios F–G: Concurrent moves with `expected_revision` -> `409 Conflict` -> retry with fresh revision.
  - Scenarios H–J: Reconnect sees bumped revision; removed member receives `access.revoked` + `4003` close; viewer receives events but cannot mutate.

## 2. Missing Scenarios to Add
- Editor attempting `PATCH /api/tasks/<id>/` with `{"column": <stranger_col_id>}` -> must return `403`.
- Editor attempting `PATCH /api/columns/<id>/` with `{"board": <stranger_board_id>}` -> must return `403` or ignore read-only field.
- Client receiving `task.updated` while editing in `TaskDetailDrawer` -> must not lose unsaved form input.
