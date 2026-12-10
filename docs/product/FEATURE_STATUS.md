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
| Tasks CRUD & DnD Move | **Implemented (Rich-Text Upgraded)** | `tasks/views.py`, `tasks/rich_text.py`, `TaskDetailDrawer.tsx`, `RichTextEditor.tsx` | Tiptap rich-text descriptions with server-side sanitization & plain-text compatibility; `TaskDetailDrawer` now preserves unsaved edits on remote `task.updated`. Cross-board `column` `PATCH` bug remains. |
| Real-Time WebSocket Sync | **Implemented (Gaps)** | `boards/consumers.py`, `useBoardRealtime.ts`, `boardSync.ts` | Single-process `InMemoryChannelLayer`; no revision-gap resync on live events. |
| Task Assignees / Labels / Subtasks / Comments / Attachments | **Not Implemented** | — | Planned. |
| Activity Log / Notifications / Invitations / Workspaces | **Not Implemented** | — | Planned. |
