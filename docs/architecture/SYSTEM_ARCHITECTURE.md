# System Architecture

> **Purpose:** End-to-end technical architecture of Kanly, showing how the React SPA, Django REST API, Daphne ASGI/WebSocket server, and PostgreSQL database interact.

---

## 1. High-Level Topology

Kanly is a decoupled two-tier web application:
- **Frontend (`taskboard_frontend/`):** Single-Page Application built with React 19, TypeScript, Vite, TanStack Router, TanStack Query, Axios, and dnd-kit. Configured for SPA routing via `vercel.json`.
- **Backend (`taskboard_backend/`):** Monolithic Django 6.1.3 project serving both HTTP REST (`/api/*`) via Django REST Framework and WebSockets (`/ws/boards/<board_id>/`) via Django Channels 4.3.2 and Daphne 4.2.3 (`backend/asgi.py`).
- **Database:** PostgreSQL configured via `DATABASE_URL` (`dj-database-url`).
- **External Integrations:** Google Fonts (`Plus Jakarta Sans` in `taskboard_frontend/index.html`). No email, object storage, OAuth, or billing integrations exist yet.

```mermaid
flowchart LR
  User["Browser (React + Vite SPA)"]
  API["DRF REST API (/api/*)"]
  WS["Channels BoardConsumer (/ws/boards/<id>/)"]
  Layer["Channel Layer (InMemoryChannelLayer)"]
  DB[("PostgreSQL")]

  User -- "HTTPS + Authorization: Token <knox>" --> API
  User <-- "WSS /ws/boards/<id>/?token=<knox>" --> WS
  API -- "ORM + select_for_update()" --> DB
  API -- "transaction.on_commit() group_send" --> Layer
  Layer -- "board_event / access_revoked" --> WS
```

---

## 2. Request & Event Lifecycle

1. **Initial Load:** Client calls `GET /api/boards/<id>/details/` which returns `BoardDetail` (board metadata, `revision`, `role`, `is_owner`, ordered `columns`, and ordered `tasks`).
2. **WebSocket Subscription:** `useBoardRealtime` opens `ws/boards/<id>/?token=<knox>`. `KnoxTokenAuthMiddleware` authenticates the token, `BoardConsumer.connect()` checks `can_view_board()`, joins groups `board_<id>` and `board_<id>_user_<user_id>`, and sends `connection.ready` with the current `board.revision`.
3. **Mutation:** Client sends `POST`/`PATCH`/`DELETE` with optional `expected_revision` (body or `X-Board-Revision` header). Backend locks `Board` row, validates revision (or returns `409 Conflict`), mutates DB, increments `Board.revision`, and schedules `publish_board_event()` on `transaction.on_commit()`.
4. **Broadcast:** All connected clients on `board_<id>` receive the event and apply it to TanStack Query cache via `applyBoardRealtimeEvent()`.

---

## 3. Architectural Constraints (Verified)

- **Single-Process Channel Layer:** `backend/settings.py` configures `channels.layers.InMemoryChannelLayer`. Running multiple Daphne workers or containers will break cross-process WebSocket broadcasts until replaced with Redis (`channels_redis`).
- **Related Docs:** [FRONTEND_ARCHITECTURE.md](./FRONTEND_ARCHITECTURE.md), [BACKEND_ARCHITECTURE.md](./BACKEND_ARCHITECTURE.md), [REALTIME_ARCHITECTURE.md](./REALTIME_ARCHITECTURE.md).
