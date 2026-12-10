# Kanly — Changelog

> **Purpose:** Chronological history of meaningful engineering, product, and documentation changes.

---

## [Unreleased] — Pre-Documentation Baseline

*Historical commit timestamps prior to 2026-12-10 are undocumented in this file; the entries below reflect the verified state of the repository at the time the documentation system was established.*

### 2026-12-10 — Rich-Text Task Descriptions (Tiptap)
- **Added (Frontend):** `RichTextEditor.tsx` (Tiptap with StarterKit, Underline, Link, TaskList, TaskItem, Placeholder) in Forest Minimal styling (`src/index.css`), `src/lib/richText.ts` (sanitization, plain-text conversion, card preview), and Vitest unit/component tests (`src/lib/richText.test.ts`, `src/components/kanban/TaskDetailDrawer.test.tsx`).
- **Changed (Frontend):** Widened Kanban columns and cards via `--kanban-col-width` (`344px` desktop, responsive below `520px`), removed height clamping on `.task-card-rich-preview` so cards expand naturally for rich-text descriptions, and matched `DragOverlay` / skeleton widths in `BoardWorkspacePage.tsx`.
- **Changed (Frontend):** Upgraded `TaskDetailDrawer.tsx` to use lazy-loaded `RichTextEditor`, preserve unsaved local edits on remote `task.updated` events (`key={task.id}` + dirty tracking), and avoid overwriting legacy plain-text descriptions unless edited. Updated `TaskCard.tsx` to render compact formatted rich-text previews via `RichTextPreview.tsx` (preserving bold, italic, underline, strike, headings, lists, checklists, inline code, blockquotes, and safe links without Tiptap editor overhead).
- **Added (Backend):** `tasks/rich_text.py` allowlist sanitizer & URL scheme validator wired into `TaskSerializer.validate_description` (`tasks/task_serializers.py`), plus `TaskRichTextDescriptionTests` (`tasks/tests.py`). No database schema or migration changes were required.

### 2026-12-10 — Engineering Documentation & Handoff System
- **Added:** Complete `docs/` knowledge base covering architecture, product status, database schema, API contracts, Forest Minimal design system, engineering guidelines, audits, and AI agent instructions.
- **Identified (Read-Only Audit):** Cross-board `PATCH` authorization gaps in `TaskDetailApi` and `ColumnDetailApi`, `TaskDetailDrawer` form-wipe on remote `task.updated`, `boardSync.ts` revision gap issue, `BoardsPage` N+1 member queries, and outdated notice in `BoardMembersPage.tsx`.

### Verified Existing Capabilities in Codebase (Pre-2026-12-10)
- **Backend (`taskboard_backend`):**
  - `accounts`: Custom email-based `CustomUser` model and Knox token auth (`register`, `login`, `logout`, `me`).
  - `boards`: `Board` (with `revision` field from `0002_board_revision.py`) and `BoardMember` (`editor`/`viewer`) models, RBAC permissions (`IsBoardOwnerOrReadOnly`, `CanEditBoardContentOrReadOnly`), and Django Channels `BoardConsumer` with `KnoxTokenAuthMiddleware`.
  - `columns` & `tasks`: Ordered `Column` and `Task` models with atomic move endpoints (`/move/`), row-level locking (`select_for_update`), and post-commit WebSocket event publishing.
  - `tests`: Comprehensive RBAC tests (`boards/tests.py`) and real-time WebSocket tests (`boards/test_realtime.py`).
- **Frontend (`taskboard_frontend`):**
  - React 19 + TypeScript + Vite + TanStack Router + TanStack Query + dnd-kit SPA.
  - Forest Minimal design system in `src/index.css`.
  - Pages for Login, Register, Dashboard, Boards, BoardWorkspace (with DnD and `TaskDetailDrawer`), BoardMembers, and AccountSettings.
  - Real-time WebSocket hook (`useBoardRealtime`) and idempotent cache reducer (`applyBoardRealtimeEvent`).
