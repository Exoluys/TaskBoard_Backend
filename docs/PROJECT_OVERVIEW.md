# Kanly — Project Overview

> **Purpose:** High-level introduction to Kanly's product scope, verified technology stack, repository layout, and core architectural model.

---

## 1. What Is Kanly?

**Kanly** is a collaborative Kanban project management web application designed for startups and small teams. It provides a calm, distraction-free workspace ("Forest Minimal" design system) where users can create boards, organize work into columns and prioritized tasks, drag and drop items, invite collaborators with role-based access (`owner`, `editor`, `viewer`), and see changes in real time over WebSockets.

---

## 2. Verified Technology Stack

All versions below are verified directly from `taskboard_backend/requirements.txt`, `taskboard_backend/backend/settings.py`, and `taskboard_frontend/package.json`.

### Backend (`taskboard_backend/`)
- **Language / Framework:** Python, Django `6.1.3`, Django REST Framework `3.18.3`
- **Authentication:** `django-rest-knox` `5.1.1` (token-based `Token <key>` authentication)
- **Real-time:** `channels` `4.3.2` + `daphne` `4.2.3` (ASGI server) using `channels.layers.InMemoryChannelLayer`
- **Database:** PostgreSQL (`psycopg2-binary` `2.9.13`) configured via `dj-database-url` `3.1.2` and `python-decouple` `3.8`
- **CORS:** `django-cors-headers` `4.9.0` (allows `x-board-revision` custom header)

### Frontend (`taskboard_frontend/`)
- **Framework / Build:** React `^19.3.1`, TypeScript `~6.0.3`, Vite `^8.3.6`
- **Routing:** `@tanstack/react-router` `^1.170.46` (code-based route tree in `src/App.tsx`)
- **Server State:** `@tanstack/react-query` `^5.107.2`
- **HTTP Client:** `axios` `^1.21.1`
- **Drag & Drop:** `@dnd-kit/core` `^6.3.1`, `@dnd-kit/sortable` `^10.0.0`, `@dnd-kit/utilities` `^3.2.2`
- **Styling:** Tailwind CSS `^4.3.5` (`@tailwindcss/vite`) + custom CSS tokens in `src/index.css`
- **Toasts:** `sonner` `^2.0.8`
- **Hosting Config:** `vercel.json` SPA rewrite to `/index.html`

---

## 3. Repository Structure

```text
TaskBoard/
├── AGENTS.md                 # Root engineering (Ponytail) & design (Impeccable) rules
├── docs/                     # Permanent engineering & product documentation (this folder)
├── taskboard_backend/        # Django + DRF + Channels API & WebSocket server
│   ├── accounts/             # CustomUser model, register/login/logout/me APIs
│   ├── backend/              # Settings, root URLs, ASGI/WSGI entry points
│   ├── boards/               # Board & BoardMember models, RBAC, WebSocket consumer & sync
│   ├── columns/              # Column model, CRUD & reorder APIs
│   └── tasks/                # Task model, CRUD & move APIs
└── taskboard_frontend/       # React + TypeScript + Vite SPA
    └── src/
        ├── api/              # Axios client & typed endpoint wrappers
        ├── components/       # AppShell, Sidebar, UI primitives, Kanban components
        ├── hooks/            # useBoardRealtime WebSocket hook
        ├── lib/              # auth storage, boardSync reducer, date helpers
        ├── pages/            # Auth, Dashboard, Boards, BoardWorkspace, BoardMembers, Settings
        └── types/            # TypeScript API & WebSocket event interfaces
```

---

## 4. Core Architectural Model

1. **REST for Mutations & Initial Loads:** The React SPA fetches board details (`GET /api/boards/<id>/details/`) and sends all mutations (`POST`/`PATCH`/`DELETE`) over HTTP with a Knox `Token` header and optional `expected_revision` / `X-Board-Revision` optimistic lock.
2. **PostgreSQL Row Locking + Revision Counter:** Mutating endpoints wrap work in `@transaction.atomic`, acquire a row lock on `Board` via `lock_and_bump_board()` (`select_for_update()`), validate `expected_revision` if supplied, and increment `Board.revision`.
3. **Post-Commit WebSocket Broadcast:** After DB commit (`transaction.on_commit()`), `publish_board_event()` pushes a JSON event to the `board_<id>` Channels group. Connected clients apply the event idempotently to their TanStack Query cache via `applyBoardRealtimeEvent()`.

---

## 5. Related Documentation

- [PROJECT_STATUS.md](./PROJECT_STATUS.md) — What works today and what is broken or missing
- [architecture/SYSTEM_ARCHITECTURE.md](./architecture/SYSTEM_ARCHITECTURE.md) — Detailed system diagrams
- [handoff/AI_AGENT_INSTRUCTIONS.md](./handoff/AI_AGENT_INSTRUCTIONS.md) — Rules before editing code
