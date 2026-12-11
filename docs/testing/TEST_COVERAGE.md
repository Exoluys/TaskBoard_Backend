# Test Coverage

> **Purpose:** Inventory of existing automated test files and verified coverage gaps.

---

## 0. Latest Baseline Execution (2026-12-10)
- **Django System Check (`manage.py check`):** Passed (`0` issues).
- **Django Test Suite (`manage.py test boards tasks --verbosity=2` against PostgreSQL):** **Passed** (`8` in `SharedBoardRBACTests`, `3` in `RealtimeBoardSyncTests`, `13` in `tasks/tests.py` covering rich-text, completion/overdue, reminders/notifications, custom labels, task comments, task activity history, and activity-driven notifications). *(Requires running outside the sandbox to reach host PostgreSQL on `localhost:5432`.)*
- **Frontend (`npm test`, `npm run build`, `npm run lint`, `npx tsc --noEmit`):** Vitest (`^5.1.2`) + `@testing-library/react` (`^16.3.3`) + `@testing-library/jest-dom` (`^8.0.0`) + `jsdom` (`^29.1.1`) are installed. `16/16` tests in `src/lib/date.test.ts`, `src/lib/richText.test.ts`, `src/components/AuthGuard.test.tsx`, `src/components/kanban/TaskCard.test.tsx`, and `src/components/kanban/TaskDetailDrawer.test.tsx` passed (`npm test`), `npm run build` (`next build --webpack`) passed across all 9 routes, `npx tsc --noEmit` passed, and `npm run lint` passed. (`jest` and `@testing-library/user-event` are not installed.)

---

## 1. Existing Test Files

| File | Test Class | Covered Areas |
|---|---|---|
| `boards/tests.py` | `SharedBoardRBACTests` | Unauthenticated 401s, board list/detail visibility by role, owner/editor/viewer permissions, member management & revocation, task/column movement, cross-board move guard on `/tasks/<id>/move/`. |
| `boards/test_realtime.py` | `RealtimeBoardSyncTests` | WS `connection.ready`, live `task.created`/`moved`/`updated`/`deleted`, `column.created`, `expected_revision` `409` conflict & retry, outsider WS rejection, viewer read-only WS, reconnect revision sync, `access.revoked` on member removal. |
| `accounts/tests.py` | *(Empty)* | Placeholder only. |
| `columns/tests.py` | *(Empty)* | Placeholder only. |
| `tasks/tests.py` | `TaskRichTextDescriptionTests` | Rich-text task creation/update/retrieval, legacy plain-text compatibility, empty doc normalization, unsafe node/URL rejection, RBAC enforcement. |

## 2. Verified Uncovered Gaps
- `POST /api/accounts/register/`, `login/`, `logout/`, `GET /api/accounts/me/`.
- `GET /api/columns/`, `GET /api/columns/<id>/details/`, `GET /api/tasks/`.
- Cross-board `PATCH` exploit on `PATCH /api/tasks/<id>/` and `PATCH /api/columns/<id>/`.
- `BoardMemberApi` bulk `PATCH` and `DELETE` endpoints.
- All frontend components, hooks, and `applyBoardRealtimeEvent()`.
