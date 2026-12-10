# Feature Status Matrix

> **Purpose:** Granular status of every product capability. Never mark a planned feature as implemented.

| Feature | Status | Source Evidence | Notes |
|---|---|---|---|
| User Registration & Login | **Implemented** | `accounts/views.py`, `LoginPage.tsx`, `RegisterPage.tsx` | Missing backend tests in `accounts/tests.py`. |
| Forgot Password / Reset | **Not Implemented** | `LoginPage.tsx` (`forgotNoteOpen`) | Static UI note only. |
| Profile Editing | **Not Implemented** | `AccountSettingsPage.tsx`, `MeApi` | Backend `MeApi` is `RetrieveAPIView` (read-only). |
| Board CRUD & Dashboard | **Implemented** | `boards/views.py`, `DashboardPage.tsx`, `BoardsPage.tsx` | `BoardsPage` has N+1 member count queries. |
| Board RBAC (`owner`/`editor`/`viewer`) | **Implemented** | `boards/permissions.py`, `boards/tests.py` | `BoardMembersPage.tsx` has an outdated notice claiming owner-only enforcement. |
| Board Members (by User ID) | **Partially Implemented** | `BoardMemberApi`, `BoardMembersPage.tsx` | No user search; returns user ID without name/email. |
| Columns CRUD & DnD Reorder | **Implemented (Bug)** | `columns/views.py`, `BoardWorkspacePage.tsx` | `ColumnSerializer` leaves `board`/`position` writable on `PATCH`. |
| Tasks CRUD, DnD Move, Completion & Overdue | **Implemented** | `tasks/views.py`, `TaskCard.tsx`, `TaskDetailDrawer.tsx`, `BoardWorkspacePage.tsx`, `DashboardPage.tsx`, `CompletedTasksPage.tsx` | Supports `is_completed`/`completed_at`, `/complete/` & `/restore/` endpoints, due-date status indicators, board filters, Dashboard overdue section, and `/completed-tasks` page. Cross-board `column` `PATCH` bug remains. |
| Real-Time WebSocket Sync | **Implemented (Gaps)** | `boards/consumers.py`, `useBoardRealtime.ts`, `boardSync.ts` | Single-process `InMemoryChannelLayer`; no revision-gap resync on live events. |
| Custom Labels (Board-Scoped) | **Implemented** | `boards/models.py`, `boards/views.py`, `TaskCard.tsx`, `TaskDetailDrawer.tsx`, `BoardWorkspacePage.tsx` | Curated 6-color Forest Minimal palette, case-insensitive unique names per board, `owner`/`editor` CRUD, `viewer` read/filter, M2M task assignment, and `label.*` WebSocket sync. |
| Task Assignees / Subtasks / Comments / Attachments | **Not Implemented** | — | Planned. |
| Activity Log / Notifications / Invitations / Workspaces | **Not Implemented** | — | Planned. |
