# Next Steps

> **Purpose:** Prioritized implementation order, dependencies, and pending architectural decisions.

---

## 1. Immediate Priorities (Safe to Implement Now)
1. **Fix Cross-Board Authorization Bugs:** Make `column` read-only on `TaskSerializer` and `board`/`position` read-only on `ColumnSerializer` (or enforce `can_edit_board` on destination), and add regression tests.
2. **Fix Real-Time & Drawer Sync Bugs:**
   - Detect revision gaps (`event.revision > board.revision + 1`) in `boardSync.ts` and trigger `board-detail` invalidation.
   - Stop keying `TaskDetailForm` on `task.updated_at` in `TaskDetailDrawer.tsx`; preserve user drafts and surface conflict warnings.
   - Remove redundant `invalidateQueries(['board-detail', boardId])` where WS already updates cache.
3. **UI & Test Cleanup:** Remove outdated notice in `BoardMembersPage.tsx`, add `accounts/tests.py` coverage, and annotate `member_count` on `BoardSerializer` to remove N+1 queries in `BoardsPage.tsx`.

## 2. Pending Architectural Decisions
- **Workspaces:** Decide whether to introduce a `Workspace` parent model above `Board` or keep user-owned boards with email invitations.
- **Concurrency Granularity:** Decide whether to keep board-wide `Board.revision` or add per-task `version` for field edits.
- **Infrastructure:** Confirm Redis availability for `channels_redis` and storage backend (local vs. S3) for future `TaskAttachment` support.
