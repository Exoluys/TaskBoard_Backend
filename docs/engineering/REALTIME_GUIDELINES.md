# Real-Time Guidelines

> **Purpose:** Rules for adding or modifying WebSocket events in Kanly.

---

## 1. Backend Rules
1. Always acquire the board lock via `lock_and_bump_board(board_id, expected_revision)` inside `@transaction.atomic` before mutating board-scoped state.
2. Always emit events via `publish_board_event()` (`boards/realtime.py`), which defers dispatch to `transaction.on_commit()`.
3. Include `event_id` (UUID4), `type`, `board_id`, `revision`, `resource_id`, `actor_id`, and `data`.
4. For access revocation, call `revoke_user_board_subscription(board_id, user_id)` so `BoardConsumer` closes the user's socket with `4003`.

## 2. Frontend Rules
1. Handle new event types in `applyBoardRealtimeEvent()` (`src/lib/boardSync.ts`) as pure, idempotent transformations.
2. **Gap Detection (Recommended Fix):** If `event.revision > board.revision + 1`, trigger `queryClient.invalidateQueries({ queryKey: ['board-detail', boardId] })` so missed events are recovered.
3. **Preserve User Input:** Never key editable forms on `task.updated_at`; instead, keep local draft state and notify the user if the underlying record changed remotely.
