# Real-Time Architecture

> **Purpose:** Document Kanly's WebSocket synchronization architecture, event contracts, concurrency handling, and known sync defects.

---

## 1. Backend WebSocket Pipeline

- **Routing (`boards/routing.py`):** `ws/boards/(?P<board_id>\d+)/$` -> `BoardConsumer`.
- **Connection (`boards/consumers.py`):**
  1. `KnoxTokenAuthMiddleware` authenticates `scope["user"]`.
  2. Unauthenticated users are closed with code `4001`.
  3. `_check_board_access()` verifies `can_view_board(user, board)`; non-members are closed with code `4003`.
  4. Joins two Channels groups: `board_<board_id>` (board-wide events) and `board_<board_id>_user_<user_id>` (targeted revocation).
  5. Sends `{"type": "connection.ready", "board_id": <id>, "revision": <rev>}`.
- **Event Publishing (`boards/realtime.py`):**
  - `publish_board_event()` wraps `channel_layer.group_send` in `transaction.on_commit()`.
  - Envelope: `{event_id (UUID4), type, board_id, revision, resource_id, actor_id, data}`.
- **Access Revocation:** Removing a member calls `revoke_user_board_subscription(board_id, user_id)`, sending `access.revoked` to `board_<id>_user_<user_id>`, discarding the group, and closing the socket with `4003`.

---

## 2. Supported Event Types

`connection.ready`, `access.revoked`, `board.updated`, `board.deleted`, `column.created`, `column.updated`, `column.deleted`, `column.moved`, `task.created`, `task.updated`, `task.deleted`, `task.moved`, `member.added`, `member.removed`, `member.role_changed`, `label.created`, `label.updated`, `label.deleted`, `comment.created`, `comment.updated`, `comment.deleted`.

---

## 3. Frontend Sync Pipeline (`useBoardRealtime.ts` & `boardSync.ts`)

- **Reconnect:** Exponential backoff (`min(10_000, 1000 * 2^attempt)`), skipped on close codes `4001`/`4003`. On reconnect (`isReconnect`), invalidates `['board-detail', boardId]`.
- **Deduplication:** Rolling 250-entry `Set<string>` of `event_id`.
- **Reducer (`applyBoardRealtimeEvent`):** Pure function updating `['board-detail', boardId]` in TanStack Query cache when `event.revision > board.revision`.

---

## 4. Verified Real-Time Sync Issues

1. **Silent Gap Loss:** `applyBoardRealtimeEvent` skips `event.revision <= board.revision`, but if `event.revision > board.revision + 1` (missed intermediate event), it jumps `board.revision` forward without invalidating `board-detail`.
2. **InMemoryChannelLayer:** Single-process only (`backend/settings.py`); multi-worker deployments will drop broadcasts across workers.
3. **Drawer Form Wipe:** `TaskDetailDrawer.tsx` keys `TaskDetailForm` by `${task.id}-${task.updated_at}`, so an incoming `task.updated` event remounts the form and erases unsaved edits.
4. **Redundant Actor Refetch:** Every mutation invalidates `['board-detail', boardId]` even though the actor receives the same WebSocket event.
5. **Cross-Board `task.moved`:** `TaskMoveApi` only publishes `task.moved` to `source_board_id`, not `dest_board_id`.
