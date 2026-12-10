# Frontend Architecture

> **Purpose:** Document the React SPA architecture in `taskboard_frontend/src/`.

---

## 1. Entry Point & Routing

- **Entry:** `src/main.tsx` mounts `<App />` (`src/App.tsx`).
- **Router:** TanStack Router (`createRouter`) with code-based routes in `src/App.tsx`:
  - `/` -> redirects to `/dashboard` if `getAuthToken()` is present, else `/login`
  - `/login` (`LoginPage`), `/register` (`RegisterPage`) — guarded by `requireGuest`
  - `/dashboard` (`DashboardPage`), `/boards` (`BoardsPage`), `/boards/$boardId` (`BoardWorkspacePage`), `/boards/$boardId/members` (`BoardMembersPage`), `/settings` (`AccountSettingsPage`) — guarded by `requireAuth`

---

## 2. Data Fetching & Caching

- **HTTP Client (`src/api/client.ts`):** Axios instance (`apiClient`) with `baseURL = VITE_API_BASE_URL || 'http://127.0.0.1:8000'`.
  - Request interceptor injects `Authorization: Token <token>` from `getAuthToken()`.
  - Response interceptor catches `401` (except on `/login/` and `/register/`), clears `localStorage`/`sessionStorage`, and redirects to `/login`.
- **Typed Endpoints (`src/api/endpoints.ts`):** `authApi`, `boardsApi`, `membersApi`, `columnsApi`, `tasksApi`.
- **TanStack Query (`src/App.tsx`):** `QueryClient` configured with `retry: 1`, `refetchOnWindowFocus: false`.

---

## 3. Kanban Workspace & Drag-and-Drop

`BoardWorkspacePage.tsx` orchestrates:
- `useQuery(['board-detail', boardId])` with fallback polling (`refetchInterval: syncStatus === 'connected' ? false : 15_000`).
- `useBoardRealtime(boardId, enabled)` for live WebSocket updates.
- `@dnd-kit/core` (`DndContext`, `PointerSensor` with 6px distance, `KeyboardSensor`) and `@dnd-kit/sortable` for reordering columns horizontally and moving tasks within/across columns.
- Local `draftColumns` state during active task drags (`handleDragStart` -> `handleDragOver` -> `handleDragEnd`), followed by `moveTaskMutation` or `moveColumnMutation` with optimistic `onMutate` cache updates.
- `TaskDetailDrawer.tsx` for editing task fields, moving columns, and deleting tasks.

---

## 4. Known Frontend Architectural Issues

1. **Redundant Refetches:** Mutations in `BoardWorkspacePage.tsx` and `TaskDetailDrawer.tsx` call `invalidateQueries(['board-detail', boardId])` even though the actor also receives the WebSocket broadcast.
2. **Drawer Form Wipe:** `TaskDetailDrawer.tsx` keys `TaskDetailForm` by `${task.id}-${task.updated_at}`. Remote `task.updated` events change `updated_at`, unmounting the form and discarding unsaved local edits.
3. **N+1 Queries on Boards List:** `BoardsPage.tsx` uses `useQueries` to call `membersApi.list(board.id)` once per owned board solely to count members.
4. **Non-Atomic Move + Edit:** `TaskDetailDrawer.tsx` issues `tasksApi.move()` then `tasksApi.update()` sequentially, assuming `boardRevision + 1`.
