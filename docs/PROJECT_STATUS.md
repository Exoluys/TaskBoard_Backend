# Kanly — Project Status

> **Purpose:** Single source of truth for the current implementation status of Kanly across all subsystems, verified against the codebase as of **2026-12-10**.

---

## 1. Overall Status Summary

Kanly has a **functional MVP core** (authentication, board/column/task CRUD, drag-and-drop, board-level RBAC, and single-process real-time WebSocket synchronization). However, **critical authorization and client-sync bugs** exist that must be resolved before adding collaborative features (comments, labels, assignees, workspaces, invitations).

| Subsystem | Status | Key Notes |
|---|---|---|
| **Authentication** | Implemented (Basic) | Knox token login/register/logout/me work; no password reset or profile update; no automated tests in `accounts/tests.py`. |
| **Boards & RBAC** | Implemented | `owner`, `editor`, `viewer` roles enforced via `IsBoardOwnerOrReadOnly` and `CanEditBoardContentOrReadOnly`. |
| **Columns & Tasks** | Implemented (Completion & Overdue) | CRUD + move + complete/restore endpoints work. Tasks support `is_completed`/`completed_at` (`0002_task_completed_at_task_is_completed`), Tiptap rich-text descriptions (`tasks/rich_text.py`), due-date status classification (`overdue`/`due-today`/`upcoming`), board filters, Dashboard overdue section, and `/completed-tasks` sidebar page. Cross-board `PATCH` authorization gaps in `TaskSerializer` / `ColumnSerializer` remain open. |
| **Member Management** | Partially Implemented | Backend supports add/update/remove by user ID; frontend requires raw numeric User ID and lacks user search or email invitations. |
| **Real-Time Sync** | Implemented (Has Gaps) | Channels WebSocket broadcasts work on `InMemoryChannelLayer`; client lacks revision-gap detection (`event.revision > local + 1`). `TaskDetailDrawer` now preserves unsaved edits via `key={task.id}`. |
| **Frontend UI** | Implemented (Next.js App Router) | Migrated from Vite + TanStack Router to Next.js `^16.5.1` App Router + TanStack Query. Forest Minimal UI preserved across all 8 routes. |
| **Testing** | Partial (Backend + Unit) | `boards/tests.py` (RBAC), `boards/test_realtime.py` (WS), and `tasks/tests.py` (5 rich-text tests) exist; `accounts` and `columns` test files are empty. Frontend has 14 Vitest unit tests (`richText.test.ts`, `AuthGuard.test.tsx`, `TaskCard.test.tsx`, `TaskDetailDrawer.test.tsx`). |

---

## 2. Active Critical Issues (Must Fix Before Feature Expansion)

1. **Cross-Board Task Move via `PATCH /api/tasks/<pk>/`** ([tasks/task_serializers.py](file:///c:/Users/Jiya%20Jai/OneDrive/Desktop/J@i/Resume%20Projects/TaskBoard/taskboard_backend/tasks/task_serializers.py), [tasks/views.py](file:///c:/Users/Jiya%20Jai/OneDrive/Desktop/J@i/Resume%20Projects/TaskBoard/taskboard_backend/tasks/views.py#L62-L83)) — `TaskSerializer` does not mark `column` read-only and `TaskDetailApi.perform_update` does not check `can_edit_board` on the new column's board.
2. **Cross-Board Column Move / Position Corruption via `PATCH /api/columns/<pk>/`** ([columns/column_seralizers.py](file:///c:/Users/Jiya%20Jai/OneDrive/Desktop/J@i/Resume%20Projects/TaskBoard/taskboard_backend/columns/column_seralizers.py), [columns/views.py](file:///c:/Users/Jiya%20Jai/OneDrive/Desktop/J@i/Resume%20Projects/TaskBoard/taskboard_backend/columns/views.py#L63-L84)) — `ColumnSerializer` leaves `board` and `position` writable.
3. **TaskDetailDrawer Conflict Notice:** `TaskDetailDrawer.tsx` was updated to key `TaskDetailForm` by `task.id` (fixing form remount/data loss), and preserves unsaved drafts while surfacing a remote-update notice.
4. **Silent Event Gap Loss in `boardSync.ts`** ([boardSync.ts](file:///c:/Users/Jiya%20Jai/OneDrive/Desktop/J@i/Resume%20Projects/TaskBoard/taskboard_frontend/src/lib/boardSync.ts#L11-L19)) — Missing intermediate revisions are not detected during live WebSocket playback.
5. **Single-Process `InMemoryChannelLayer`** ([settings.py](file:///c:/Users/Jiya%20Jai/OneDrive/Desktop/J@i/Resume%20Projects/TaskBoard/taskboard_backend/backend/settings.py#L86-L90)) — Blocks horizontal scaling or multi-worker ASGI deployments.

---

## 3. Engineering Baseline & Unverified Areas

- **Git Baseline:** Branch `main` (tracking `origin/main`), HEAD `53d31ab` (*"Add board RBAC permissions, Channels WebSocket sync, revision locking, and tests"*). Only `docs/` is untracked.
- **Django System Check (`.venv\Scripts\python.exe taskboard_backend\manage.py check`):** **Passed** (`System check identified no issues (0 silenced).`).
- **Frontend Production Build (`npm run build` / `next build --webpack`):** **Passed** (all 8 App Router routes compiled).
- **Frontend Lint (`npm run lint` / `eslint .`):** **Passed** (exit code `0`).
- **Django Test Suite (`manage.py test`):** **Passed (16/16 tests)** against PostgreSQL (`8` in `boards/tests.py`, `3` in `boards/test_realtime.py`, `5` in `tasks/tests.py`).
- **Live Database State:** Test database migrations applied and verified cleanly during `manage.py test`; production/dev `taskboard_db` row data was not queried directly.

---

## 4. Related Documentation

- [audits/TECHNICAL_GAP_ANALYSIS.md](./audits/TECHNICAL_GAP_ANALYSIS.md) — Full technical gap report
- [handoff/CURRENT_WORK.md](./handoff/CURRENT_WORK.md) — Active work & blockers
- [handoff/NEXT_STEPS.md](./handoff/NEXT_STEPS.md) — Prioritized next actions
