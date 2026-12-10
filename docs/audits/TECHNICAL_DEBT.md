# Technical Debt

> **Purpose:** Track codebase debt, unused artifacts, and cleanup targets.

---

1. **Filename Typo:** `taskboard_backend/columns/column_seralizers.py` (missing `i` in `serializers`).
2. **Stale Artifacts:**
   - `taskboard_backend/db.sqlite3` (unused; PostgreSQL is configured in `.env`).
   - `taskboard_backend/package-lock.json` (unused Node lockfile in Django backend).
   - `taskboard_frontend/README.md` (unedited Vite starter template).
3. **Outdated UI Notice:** `BoardMembersPage.tsx` lines 144–160 claim column/task permissions are owner-only.
4. **Inconsistent Error Keys:** Backend mixes DRF `{"detail": ...}` with custom `{"details": ...}` in `ColumnMoveApi`, `TaskMoveApi`, and `BoardMemberApi`.
5. **Untested Apps:** `accounts/tests.py`, `columns/tests.py`, `tasks/tests.py` are empty; frontend has no test suite.
6. **Non-Atomic Move+Edit in `TaskDetailDrawer.tsx`:** Sequential `tasksApi.move()` then `tasksApi.update()` assumes `boardRevision + 1`.
