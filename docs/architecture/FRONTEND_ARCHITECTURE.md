# Frontend Architecture

> **Purpose:** Document the Next.js App Router + TanStack Query architecture in `taskboard_frontend/src/`.

---

## 1. Entry Point & Routing

- **Entry:** `src/app/layout.tsx` (Server Component) wraps the app in `src/components/Providers.tsx` (`"use client"`, `QueryClientProvider` + `Toaster`) and loads `src/app/globals.css`.
- **Router:** Next.js App Router (`src/app/`):
  - `/` (`src/app/page.tsx`) -> redirects to `/dashboard` if `getAuthToken()` is present, else `/login`
  - `/login` (`src/app/login/page.tsx`), `/register` (`src/app/register/page.tsx`) — guarded by `RequireGuest` (`src/components/AuthGuard.tsx`)
  - `/dashboard` (`src/app/dashboard/page.tsx`), `/boards` (`src/app/boards/page.tsx`), `/boards/[boardId]` (`src/app/boards/[boardId]/page.tsx`), `/boards/[boardId]/members` (`src/app/boards/[boardId]/members/page.tsx`), `/settings` (`src/app/settings/page.tsx`) — guarded by `RequireAuth` (`src/components/AuthGuard.tsx`)
  - Views live in `src/views/` as Client Components (`"use client"`).

---

## 2. Data Fetching & Caching

- **HTTP Client (`src/api/client.ts`):** Axios instance (`apiClient`) with `baseURL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://127.0.0.1:8000'`.
  - Request interceptor injects `Authorization: Token <token>` from `getAuthToken()`.
  - Response interceptor catches `401` (except on `/login/` and `/register/`), clears `localStorage`/`sessionStorage`, and redirects to `/login`.
- **Typed Endpoints (`src/api/endpoints.ts`):** `authApi`, `boardsApi`, `membersApi`, `columnsApi`, `tasksApi`.
- **TanStack Query (`src/components/Providers.tsx`):** `QueryClient` instantiated per browser session via `useState` with `retry: 1`, `refetchOnWindowFocus: false`.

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
2. **Drawer Conflict Handling:** `TaskDetailDrawer.tsx` keys `TaskDetailForm` by `task.id` (preserving unsaved local edits across remote `task.updated` events).
3. **N+1 Queries on Boards List:** `BoardsPage.tsx` uses `useQueries` to call `membersApi.list(board.id)` once per owned board solely to count members.
4. **Non-Atomic Move + Edit:** `TaskDetailDrawer.tsx` issues `tasksApi.move()` then `tasksApi.update()` sequentially, assuming `boardRevision + 1`.
