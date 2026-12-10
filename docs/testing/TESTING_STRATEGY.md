# Testing Strategy

> **Purpose:** Define how Kanly tests REST APIs, RBAC, WebSocket synchronization, and frontend components.

---

## 1. Current Backend Testing Approach
- **API & RBAC Tests:** `rest_framework.test.APITestCase` using `APIClient` and Knox tokens (`AuthToken.objects.create(user)[1]`), as implemented in `boards/tests.py`.
- **WebSocket & Concurrency Tests:** `django.test.TransactionTestCase` with `channels.testing.WebsocketCommunicator` against `backend.asgi.application`, as implemented in `boards/test_realtime.py`. (`TransactionTestCase` is required so `transaction.on_commit()` hooks fire during tests.)

## 2. Frontend Testing Approach
- **Actual Stack (`taskboard_frontend/package.json`):** Next.js `^16.5.1` (App Router) + React `^19.3.1` + TypeScript `~6.0.3` + TanStack Query (managed with `npm` / `package-lock.json`, `vitest.config.ts` for Vitest).
- **Installed Tools:**
  - `vitest` (`^5.1.2`) — test runner (`npm test` -> `vitest run --environment jsdom`)
  - `@testing-library/react` (`^16.3.3`) — component testing
  - `@testing-library/jest-dom` (`^8.0.0`) — DOM assertion matchers
  - `jsdom` (`^29.1.1`) — DOM environment
- **Recommended Addition (Not Yet Installed):** `@testing-library/user-event` for realistic user interaction simulation when testing complex multi-step UI flows. Do not install `jest` alongside `vitest`.
