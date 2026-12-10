# Performance Guidelines

> **Purpose:** Query efficiency, locking, and frontend rendering standards.

---

1. **Avoid N+1 Queries:**
   - Backend: Use `select_related()` and `prefetch_related()` (as in `BoardDetailSpecificApi` and `_user_boards_qs`).
   - Frontend: Avoid per-item `useQueries` fan-outs like `BoardsPage.tsx` calling `membersApi.list(board.id)` for every owned board; prefer an annotated `member_count` field on `BoardSerializer`.
2. **Short Lock Hold Times:** Keep `@transaction.atomic` blocks containing `lock_and_bump_board()` strictly limited to DB reads/writes—never perform external network calls inside the lock.
3. **Filtered List Endpoints:** Future list endpoints (`/api/columns/`, `/api/tasks/`, activity logs) should support query filtering (e.g., `?board=<id>`) and pagination.
4. **Polling Fallback:** `BoardWorkspacePage.tsx` disables polling (`refetchInterval: false`) when WebSocket status is `'connected'` and falls back to `15_000`ms only when disconnected/reconnecting.
