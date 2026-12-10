# Technical Gap Analysis

> **Purpose:** Consolidated summary of architectural, database, API, and real-time gaps verified in the codebase.

---

## 1. Database Gaps
- `Task` lacks `created_by` and `assignee` FKs.
- Missing collaboration models: `TaskComment`, `TaskAttachment`, `BoardLabel`, `Subtask`, `ActivityLog`, `Notification`, `Invitation`, `Workspace`.
- `BoardMember` lacks timestamps (`created_at`, `updated_at`).

## 2. API & Sync Gaps
- **Cross-board `PATCH` hole:** `TaskSerializer` (`column`) and `ColumnSerializer` (`board`, `position`) are writable on `PATCH /api/tasks/<pk>/` and `PATCH /api/columns/<pk>/` without destination board checks.
- **Unfiltered / unpaginated lists:** `GET /api/columns/` and `GET /api/tasks/` return all accessible records across all boards.
- **N+1 member queries:** `BoardsPage.tsx` calls `GET /api/boards/<id>/members/` once per owned board.
- **Real-time gap loss:** `boardSync.ts` does not invalidate `board-detail` when `event.revision > board.revision + 1`.
- **Drawer form wipe:** `TaskDetailDrawer.tsx` remounts `TaskDetailForm` on `task.updated_at` change, erasing unsaved edits.
- **Duplicate refetches:** Mutations in `BoardWorkspacePage.tsx` invalidate `board-detail` while also receiving the WS event.
- **Single-process Channels:** `InMemoryChannelLayer` prevents multi-worker scaling.
