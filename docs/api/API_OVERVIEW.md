# API Overview

> **Purpose:** Global HTTP conventions, authentication, headers, and conflict handling for Kanly's REST API.

---

## 1. Base URL & Format

- **Local Base URL:** `http://127.0.0.1:8000` (configured via `NEXT_PUBLIC_API_BASE_URL` in `taskboard_frontend/.env`).
- **Content Type:** `application/json`.
- **Pagination:** None currently configured; all list endpoints return raw JSON arrays.

---

## 2. Authentication

- **Header:** `Authorization: Token <knox_token>`
- **Default Policy:** Endpoints use `IsAuthenticated` except `POST /api/accounts/register/` and `POST /api/accounts/login/` (`AllowAny`).
- **401 Handling:** Frontend `apiClient` (`src/api/client.ts`) clears stored session tokens and redirects to `/login` on any `401` outside login/register.

---

## 3. Optimistic Concurrency (`expected_revision` / `X-Board-Revision`)

Mutating endpoints on boards, columns, and tasks accept an optional board revision via:
- JSON body field: `expected_revision` (integer), **or**
- HTTP header: `X-Board-Revision` (allowed by `CORS_ALLOW_HEADERS` in `backend/settings.py`) — used for `DELETE` requests in `src/api/endpoints.ts`.

If supplied and `int(expected_revision) != board.revision`, `lock_and_bump_board()` (`boards/realtime.py`) raises `StaleBoardRevisionError`:
```json
{
  "detail": "Board has been updated by another user. Latest state fetched.",
  "code": "stale_revision",
  "current_revision": 12
}
```
HTTP Status: `409 Conflict`.
