# Kanly — Architectural Decision Records (ADR)

> **Purpose:** Record significant architectural decisions, their context, alternatives, and consequences. Unknown historical rationale is explicitly marked as undocumented rather than fabricated.

---

## ADR-001: Email-Based Custom User Model (`accounts.CustomUser`)
- **Date:** Undocumented (initial project setup)
- **Status:** Accepted (Implemented in `taskboard_backend/accounts/models.py`)
- **Context:** Standard SaaS login uses email + password rather than username.
- **Decision:** Subclass `AbstractBaseUser` and `PermissionsMixin` with `USERNAME_FIELD = "email"` and `AUTH_USER_MODEL = "accounts.CustomUser"`.
- **Consequences:** All FKs reference `settings.AUTH_USER_MODEL`. `REQUIRED_FIELDS = []` means `createsuperuser` does not prompt for `first_name` or `last_name`.

---

## ADR-002: Django REST Knox for Token Authentication
- **Date:** Undocumented (initial project setup)
- **Status:** Accepted (Implemented in `backend/settings.py`, `accounts/views.py`, `boards/ws_auth.py`)
- **Context:** Stateless/token API authentication for a decoupled React SPA and WebSocket connections.
- **Alternatives Considered:** Undocumented (e.g., JWT / SimpleJWT, Django session cookies).
- **Decision:** Use `django-rest-knox` (`knox.auth.TokenAuthentication`) returning a per-session token on `POST /api/accounts/login/` and deleting it on `POST /api/accounts/logout/`.
- **Consequences:**
  - Tokens are stored in `localStorage` or `sessionStorage` on the frontend (`src/lib/auth.ts`).
  - WebSocket authentication passes the token via `?token=<key>` query string or `Authorization: Token <key>` header (`KnoxTokenAuthMiddleware`).
  - Default Knox settings apply (10h TTL, no custom `REST_KNOX` config in `settings.py`).

---

## ADR-003: Integer `Board.revision` + `select_for_update()` for Optimistic Concurrency
- **Date:** Undocumented (`boards/migrations/0002_board_revision.py`)
- **Status:** Accepted (Implemented in `boards/realtime.py`)
- **Context:** Multiple collaborators can reorder columns/tasks or edit board metadata simultaneously, risking lost updates or corrupted `position` sequences.
- **Decision:** Add `revision = PositiveIntegerField(default=1)` to `Board`. Mutating endpoints lock the `Board` row with `select_for_update()`, optionally verify `expected_revision` (returning `409 Conflict` with `code: "stale_revision"` on mismatch), and increment `revision`.
- **Consequences:**
  - Prevents position corruption during concurrent moves.
  - Because `revision` is board-wide, unrelated concurrent edits on different columns can still trigger a `409 Conflict` when `expected_revision` is supplied.
  - Because `expected_revision` is currently optional (`None` skips the check), clients that omit it bypass conflict detection.

---

## ADR-004: Django Channels + Post-Commit WebSocket Broadcasts
- **Date:** Undocumented
- **Status:** Accepted (Implemented in `boards/consumers.py`, `boards/realtime.py`, `backend/asgi.py`)
- **Context:** Collaborators viewing the same board need live updates without polling.
- **Decision:** Use Django Channels (`AsyncJsonWebsocketConsumer`) served by Daphne. Broadcast events via `transaction.on_commit()` only after the PostgreSQL transaction commits.
- **Consequences:**
  - Clients never receive events for rolled-back transactions.
  - Currently configured with `InMemoryChannelLayer` (`backend/settings.py`), which **must** be replaced with Redis (`channels_redis`) before running multiple ASGI workers/instances.

---

## ADR-005: TanStack Query Cache + Pure Event Reducer (`applyBoardRealtimeEvent`)
- **Date:** Undocumented
- **Status:** Accepted (Implemented in `src/hooks/useBoardRealtime.ts`, `src/lib/boardSync.ts`)
- **Context:** Real-time WebSocket events should update the Kanban board smoothly without full-page reloads.
- **Decision:** Store `BoardDetail` in TanStack Query (`['board-detail', boardId]`) and apply incoming WebSocket events through a pure reducer (`applyBoardRealtimeEvent`) with `event_id` deduplication.
- **Consequences:**
  - Instant UI updates for remote collaborators.
  - Currently, mutations also call `invalidateQueries(['board-detail', boardId])`, causing redundant full refetches for the acting user.

---

## ADR-006: Forest Minimal Design System via CSS Custom Properties
- **Date:** Undocumented
- **Status:** Accepted (Implemented in `taskboard_frontend/src/index.css`)
- **Context:** Kanly targets a calm, editorial, distraction-free UX rather than a noisy SaaS dashboard.
- **Decision:** Define warm neutral and woodland green tokens (`--bg-main: #F3F4EC`, `--forest: #344936`, `--primary-green: #536B4F`, `Plus Jakarta Sans`) in `:root` alongside utility classes (`.btn`, `.input-base`, `.eyebrow`).
- **Consequences:** All new UI components must consume existing CSS variables and primitives in `src/components/ui/Primitives.tsx`.
