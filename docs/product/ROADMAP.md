# Product & Technical Roadmap

> **Purpose:** Sequenced roadmap grounded in current technical dependencies.

---

## Phase 1: Hardening & Bug Fixes (Immediate)
- Fix cross-board `PATCH` authorization gaps in `TaskSerializer` and `ColumnSerializer`.
- Fix `TaskDetailDrawer` form state wipe on remote `task.updated` and non-atomic move+edit.
- Add revision-gap detection (`event.revision > board.revision + 1`) in `boardSync.ts`.
- Remove outdated notice in `BoardMembersPage.tsx` and eliminate N+1 member queries in `BoardsPage.tsx`.
- Add automated tests for `accounts`, `columns`, and `tasks` endpoints.

## Phase 2: Collaboration Foundations
- Enrich `BoardMemberSerializer` with user summary (`email`, `first_name`, `last_name`) and add user lookup endpoint.
- Add `Task.created_by` and `Task.assignee` FKs.
- Add `BoardLabel` + `Task.labels`, `Subtask`, and `TaskComment` models with REST + WebSocket events.
- Switch `CHANNEL_LAYERS` to Redis (`channels_redis`) for multi-worker production readiness.

## Phase 3: Team Scale & Growth
- Email-based `Invitation` model & acceptance flow.
- `ActivityLog` and `Notification` inbox.
- `Workspace` / organization layer (pending architectural decision in [../handoff/NEXT_STEPS.md](../handoff/NEXT_STEPS.md)).
- File attachments (`TaskAttachment`) and profile/password management.
