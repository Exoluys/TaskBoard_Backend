# State Management

> **Purpose:** Document TanStack Query keys, local state, optimistic updates, and storage persistence.

---

## 1. TanStack Query Keys
| Key | Scope | Source |
|---|---|---|
| `['auth-me']` | Current user | `AccountSettingsPage.tsx` |
| `['boards']` | Accessible boards list | `DashboardPage.tsx`, `BoardsPage.tsx`, `Sidebar.tsx` |
| `['board', boardId]` | Single board metadata | `BoardMembersPage.tsx` |
| `['board-detail', boardId]` | Full board + columns + tasks | `BoardWorkspacePage.tsx`, `useBoardRealtime.ts` |
| `['board-members', boardId]` | Board members list | `BoardsPage.tsx`, `BoardWorkspacePage.tsx`, `BoardMembersPage.tsx` |

## 2. Browser Storage (`src/lib/auth.ts` & `AppShell.tsx`)
- `auth_token`, `auth_user`: `localStorage` (remember me) or `sessionStorage`.
- `kanly_recent_boards`: `localStorage` (up to 6 recent board IDs).
- `kanly_sidebar_collapsed`: `localStorage` boolean string.

## 3. Optimistic Updates & Current Pitfalls
- `moveColumnMutation` and `moveTaskMutation` in `BoardWorkspacePage.tsx` snapshot `['board-detail', boardId]` in `onMutate`, update positions optimistically, roll back on `onError`, and invalidate in `onSettled`.
- **Guideline:** Avoid calling `invalidateQueries(['board-detail', boardId])` unconditionally when WebSocket events already reconcile the cache, or update cache directly from the mutation response.
