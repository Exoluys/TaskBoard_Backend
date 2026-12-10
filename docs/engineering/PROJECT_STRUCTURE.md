# Project Structure

> **Purpose:** Map the exact directory layout and responsibilities of `taskboard_backend/` and `taskboard_frontend/`.

---

## Backend (`taskboard_backend/`)
- `backend/`: Project config (`settings.py`, `urls.py`, `asgi.py`, `wsgi.py`).
- `accounts/`: `CustomUser` model, `RegisterSerializer`, `LoginSerializer`, `UserSerializer`, auth views (`accounts/views.py`).
- `boards/`: `Board` & `BoardMember` models, `permissions.py` (RBAC), `realtime.py` (locks & event publishing), `consumers.py` (WebSocket), `ws_auth.py` (Knox WS middleware), `routing.py`, `board_serializers.py`, `views.py`, `tests.py`, `test_realtime.py`.
- `columns/`: `Column` model, `column_seralizers.py` *(note existing filename typo)*, `views.py`, `urls.py`.
- `tasks/`: `Task` model, `task_serializers.py`, `views.py`, `urls.py`.

## Frontend (`taskboard_frontend/src/`)
- `api/`: `client.ts` (Axios + interceptors + error extractor), `endpoints.ts` (typed API wrappers).
- `components/`: `AppShell.tsx`, `Sidebar.tsx`, `ui/` (`Primitives.tsx`, `Icons.tsx`), `kanban/` (`SortableColumn.tsx`, `SortableTaskCard.tsx`, `TaskCard.tsx`, `TaskDetailDrawer.tsx`, `dndIds.ts`).
- `hooks/`: `useBoardRealtime.ts`.
- `lib/`: `auth.ts` (session storage & recent boards), `boardSync.ts` (WS event reducer), `date.ts`.
- `pages/`: `auth/` (`AuthLayout.tsx`, `LoginPage.tsx`, `RegisterPage.tsx`), `dashboard/` (`DashboardPage.tsx`), `boards/` (`BoardsPage.tsx`, `BoardWorkspacePage.tsx`, `BoardMembersPage.tsx`), `settings/` (`AccountSettingsPage.tsx`).
- `types/`: `api.ts`.
