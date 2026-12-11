# Kanly — Changelog

> **Purpose:** Chronological history of meaningful engineering, product, and documentation changes.

---

## [Unreleased] — Pre-Documentation Baseline

*Historical commit timestamps prior to 2026-12-10 are undocumented in this file; the entries below reflect the verified state of the repository at the time the documentation system was established.*

### 2026-12-11 — OTP-Based Password Reset
- **Added (Backend):** `accounts.PasswordResetOTP` (`accounts/migrations/0002_passwordresetotp.py`), `EMAIL_*` env config in `backend/settings.py`, `POST /api/accounts/password-reset/request/`, `verify/`, `confirm/` (hashed 6-digit `secrets` OTP, 5m expiry, 60s cooldown, max 5 attempts, `10/hour` throttle, Django password validators, Knox token revocation), and `PasswordResetOTPTests`.
- **Added (Frontend):** In-memory `src/lib/resetSession.ts`, `/forgot-password`, `/verify-reset-otp`, `/reset-password` routes & pages, and "Forgot password?" link in `LoginPage.tsx`.

### 2026-12-11 — Global Calendar View & Dashboard Upcoming Deadlines
- **Added (Frontend):** `/calendar` route (`src/app/calendar/page.tsx`, `src/views/calendar/CalendarPage.tsx`), `Calendar` sidebar item (`Sidebar.tsx`), Month/Week/Agenda views, Board/Assignee/Label/Status filters, `+N more` day expansion, `@dnd-kit` drag-to-reschedule with optimistic rollback, `TaskDetailDrawer` integration, and **Upcoming deadlines** section with "View Calendar" link in `DashboardPage.tsx`.

### 2026-12-11 — Task Attachments (Private Authenticated Access)
- **Changed (Backend):** Removed public `/media/` serving in `backend/urls.py`, removed `file`/`file_url` from `TaskAttachmentSerializer` (replaced with `download_path`), added `?inline=1` and `X-Content-Type-Options: nosniff` to `TaskAttachmentDownloadApi`, and updated `TaskAttachmentTests`.
- **Changed (Frontend):** Replaced raw `/media/` links with authenticated Blob fetches (`attachmentsApi.fetchBlob`), in-app `Modal` image preview (`URL.createObjectURL` + `URL.revokeObjectURL` cleanup), and authenticated Blob downloads in `TaskAttachments.tsx`.

### 2026-12-11 — Task Attachments
- **Added (Backend):** `MEDIA_URL`/`MEDIA_ROOT` in `backend/settings.py` & `backend/urls.py`, `tasks.TaskAttachment` model (`tasks/migrations/0012_taskattachment.py`), `TaskAttachmentSerializer` (10 MB limit, disallowed executable/script extensions), `/api/tasks/<task_id>/attachments/` CRUD + `/download/` endpoints (`owner`/`editor` upload/delete, `viewer` read/download), `attachment.added`/`removed` activity logging, `attachment.created`/`deleted` WebSocket events, and `TaskAttachmentTests`.
- **Added (Frontend):** `TaskAttachment` type & `attachmentsApi`, `TaskAttachments.tsx` (upload, image thumbnail preview, view/download, remove) in `TaskDetailDrawer.tsx`, `attachment.*` formatting in `TaskActivityTimeline.tsx`, and live invalidation in `useBoardRealtime.ts`.

### 2026-12-11 — @Mentions in Task Comments (WhatsApp-Style UI & Self-Mention Guard)
- **Added (Backend):** `Notification.TYPE_MENTION` (`tasks/migrations/0011`), `BoardDetailSerializer.mentionable_members` (owner + editors + viewers), `@[Name](user:id)` + legacy `@email` parsing in `TaskCommentListCreateApi`, outsider `400` validation, self-mention token stripping, and `CommentMentionTests`.
- **Added (Frontend):** `src/lib/mentions.ts` & `mentions.test.ts`, display-name `@` autocomplete in `TaskComments.tsx` (excluding current user, including all other board members), and live WhatsApp-style Forest Minimal green pill highlighting in composer and posted/edited comments.

### 2026-12-11 — Board Invitation Notifications
- **Added (Backend):** `Notification.TYPE_BOARD_INVITATION` (`board_invitation`) and nullable `Notification.task` (`tasks/migrations/0010_alter_notification_notification_type_and_more.py`), `NotificationSerializer.task_title` `allow_null=True`, `BoardMemberApi.post` owner-only invitation notifications for newly added members, and `BoardInvitationNotificationTests`.

### 2026-12-11 — Multiple Task Assignees
- **Changed (Backend):** Replaced `Task.assignee` with `Task.assignees` M2M via data-preserving migration `0009_remove_task_assignee_task_assignees.py`, updated `TaskSerializer` (`assignees`, `assignee_ids`, deduplication, owner/editor validation), `BoardDetailSpecificApi` prefetching, `BoardMemberDetailApi` cleanup + activity, `tasks/activity.py` (`added`/`removed`), `tasks/views.py` (`task_assigned` bulk notifications to newly added users only), and `TaskAssignmentTests`.
- **Changed (Frontend):** Updated `Task` types & `tasksApi`, multi-avatar + `+N` overflow on `TaskCard.tsx`, multi-select assignee pills in `TaskDetailDrawer.tsx`, `task.assignee_changed` formatting in `TaskActivityTimeline.tsx`, and `assignee_ids` filtering in `BoardWorkspacePage.tsx`.

### 2026-12-11 — Task Assignment
- **Added (Backend):** `Task.assignee` & `Task.created_by` (`tasks/migrations/0008_task_assignee_task_created_by_and_more.py`), `Notification.TYPE_TASK_ASSIGNED`, `BoardDetailSerializer.assignable_members` (`owner` + `editor`s), `TaskSerializer` assignee validation & `assignee_detail`, transactional assignment cleanup on member removal (`boards/views.py`), `task.assignee_changed` activity logging, `task_assigned` notification (excluding self-assignment/unassignment/no-op), and `TaskAssignmentTests`.
- **Added (Frontend):** `AssignableMember` type, `MemberAvatar` (20px) on `TaskCard.tsx`, Assignee selector in `TaskDetailDrawer.tsx`, `task.assignee_changed` formatting in `TaskActivityTimeline.tsx`, and assignee filter in `BoardWorkspacePage.tsx`.

### 2026-12-11 — Activity-Driven Notifications (Phase A)
- **Added (Backend):** `Notification.notification_type` (`due_reminder`, `comment_created`, `task_completed`, `task_moved`) and nullable `Notification.actor` (`tasks/migrations/0007_notification_actor_notification_notification_type.py`), centralized `tasks/notifications.py` (`notify_board_members`, notifying `owner` + `editor`s, excluding actor & `viewer`), integrated with `reminders.py`, `TaskMoveApi`, `TaskCompleteApi`, `TaskCommentListCreateApi`, and `ActivityNotificationTests`.
- **Added (Frontend):** `NotificationBell.tsx` deep-linking to `/boards/{boardId}?task={taskId}`, `['notifications']` invalidation in `useBoardRealtime.ts` on `comment.created` and `task.moved`, and `?task=` query handling in `BoardWorkspacePage.tsx`.

### 2026-12-10 — Task Activity History
- **Added (Backend):** `tasks.TaskActivity` model (`tasks/migrations/0006_taskactivity.py`) with nullable `actor`, centralized `tasks/activity.py` diffing/recording service wired into task/comment/move/complete/restore views, `GET /api/tasks/<task_id>/activity/` (newest-first, read-only), and `TaskActivityTests`.
- **Added (Frontend):** `TaskActivity` type & `activityApi`, `TaskActivityTimeline.tsx`, `Comments` / `Activity` tab switcher in `TaskDetailDrawer.tsx`, and live `['task-activity', taskId]` invalidation in `useBoardRealtime.ts`.

### 2026-12-10 — Task Comments
- **Added (Backend):** `tasks.TaskComment` model (`tasks/migrations/0005_taskcomment.py`), `TaskCommentSerializer` (plain text, trimmed, 5000-char max, `is_edited`), `/api/tasks/<task_id>/comments/` endpoints (`owner`/`editor` create, `viewer` read-only, author edit/delete, owner moderation delete), `comment.*` WebSocket events, and `TaskCommentTests`.
- **Added (Frontend):** `TaskComment` type & `commentsApi`, `TaskComments.tsx` integrated into `TaskDetailDrawer.tsx`, and live `['task-comments', taskId]` invalidation in `useBoardRealtime.ts`.

### 2026-12-10 — Custom Labels (Board-Scoped)
- **Added (Backend):** `boards.Label` model (`boards/migrations/0003_label.py`) with curated 6-color Forest Minimal palette & case-insensitive unique name per board, `Task.labels` M2M (`tasks/migrations/0004_task_labels.py`), `/api/boards/<board>/labels/` CRUD endpoints (`owner` + `editor` write, `viewer` read), `label_ids` validation on `TaskSerializer`, prefetching in `BoardDetailSpecificApi` & `TaskListCreateApi`, and `BoardLabelTests`.
- **Added (Frontend):** `Label` type & `labelsApi`, `label.created`/`updated`/`deleted` handlers in `boardSync.ts`, compact label pills on `TaskCard.tsx`, label picker + inline label creator/deleter in `TaskDetailDrawer.tsx`, and label filtering in `BoardWorkspacePage.tsx`.

### 2026-12-10 — Automatic Task Due-Date Reminders & In-App Notifications
- **Added (Backend):** `TaskReminder` and `Notification` models (`tasks/migrations/0003_notification_taskreminder.py`), `tasks/reminders.py` (9:00 AM configured-timezone scheduling, `select_for_update(skip_locked=True)` atomic dispatch to board owner + editors), `send_due_reminders` management command, notification endpoints (`/api/tasks/notifications/`), and `TaskReminderAndNotificationTests`.
- **Added (Frontend):** `NotificationBell.tsx` in `AppShell.tsx` top bar with unread count, notification list, mark-as-read, and board navigation.

### 2026-12-10 — Task Completion, Completed Tasks Page & Overdue Management
- **Added (Backend):** `Task.is_completed` and `Task.completed_at` (`tasks/migrations/0002_task_completed_at_task_is_completed.py`), `TaskCompleteApi` (`POST /api/tasks/<pk>/complete/`), `TaskRestoreApi` (`POST /api/tasks/<pk>/restore/`), and `TaskCompletionTests` (`tasks/tests.py`).
- **Added (Frontend):** `getDueDateStatus` (`src/lib/date.ts`, `src/lib/date.test.ts`), `/completed-tasks` sidebar route (`src/app/completed-tasks/page.tsx`, `src/views/tasks/CompletedTasksPage.tsx`), Dashboard Overdue Tasks section (`DashboardPage.tsx`), and board task filters (`All`, `Overdue`, `Due today`, `Upcoming`, `Completed`) in `BoardWorkspacePage.tsx`.
- **Changed (Frontend):** Added completion checkmark toggle, subdued completed styling, and overdue/due-today badges to `TaskCard.tsx`, disabled dragging on completed tasks in `SortableTaskCard.tsx`, and added live due-date status badges to `TaskDetailDrawer.tsx`.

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
