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
| Task Comments | **Implemented** | `tasks/models.py`, `tasks/views.py`, `TaskComments.tsx`, `TaskDetailDrawer.tsx` | Plain-text comments (max 5000 chars), `owner`/`editor` create, `viewer` read-only, author edit/delete, owner moderation delete, and `comment.*` WebSocket sync. |
| Task Activity History | **Implemented** | `tasks/activity.py`, `tasks/views.py`, `TaskActivityTimeline.tsx`, `TaskDetailDrawer.tsx` | Immutable newest-first timeline of task/comment/label/move/completion events, nullable actor, `viewer` read-only, and live WebSocket invalidation. |
| Task Assignment | **Implemented** | `tasks/models.py`, `boards/board_serializers.py`, `TaskCard.tsx`, `TaskDetailDrawer.tsx`, `BoardWorkspacePage.tsx` | Single `assignee` (`owner` + `editor`s only, `viewer`s/outsiders rejected), `created_by` auto-set, member removal cleanup, `task.assignee_changed` activity, `task_assigned` notification, avatar on `TaskCard`, selector in `TaskDetailDrawer`, and board assignee filter. |
| Global Calendar & Upcoming Deadlines | **Implemented** | `CalendarPage.tsx`, `DashboardPage.tsx`, `Sidebar.tsx` | `/calendar` route with Month/Week/Agenda views, Board/Assignee/Label/Status filters, `@dnd-kit` drag-to-reschedule, `TaskDetailDrawer` integration, and Dashboard Upcoming Deadlines section. |
| Subtasks | **Not Implemented** | — | Planned. |
| Activity-Driven Notifications | **Implemented (Phase A)** | `tasks/notifications.py`, `NotificationBell.tsx`, `useBoardRealtime.ts` | `due_reminder`, `comment_created`, `task_completed`, `task_moved` for board `owner` + `editor`s (excluding actor & `viewer`), with `/boards/{id}?task={id}` deep-linking. |
