# User Flows

> **Purpose:** Trace primary user journeys from UI components through API endpoints and database models.

---

1. **Sign In:** `LoginPage.tsx` -> `authApi.login()` -> `POST /api/accounts/login/` -> `LoginSerializer` (`authenticate`) -> `AuthToken.objects.create()` -> `setAuthSession()` -> navigate `/dashboard`.
2. **Dashboard & Board List:** `DashboardPage.tsx` / `BoardsPage.tsx` -> `boardsApi.list()` -> `GET /api/boards/` -> `accessible_boards_qs(user)`. `BoardsPage` also calls `membersApi.list(id)` per owned board.
3. **Create Board:** `AppShell.tsx` modal -> `boardsApi.create()` -> `POST /api/boards/` -> `Board.objects.create(user=req.user)` -> navigate `/boards/$boardId`.
4. **Workspace Load & Live Sync:** `BoardWorkspacePage.tsx` -> `boardsApi.getDetails(id)` (`GET /api/boards/<id>/details/`) + `useBoardRealtime(id)` (`ws/boards/<id>/?token=...`).
5. **Drag-and-Drop Task Move:** `BoardWorkspacePage.tsx` (`handleDragStart` -> `handleDragOver` updates `draftColumns` -> `handleDragEnd`) -> `moveTaskMutation` (`onMutate` optimistic update) -> `tasksApi.move()` -> `PATCH /api/tasks/<id>/move/` -> `lock_and_bump_board()` + `F()` position shifts -> `publish_board_event("task.moved")`.
6. **Edit Task in Drawer:** `TaskDetailDrawer.tsx` -> if column changed, calls `tasksApi.move()` then `tasksApi.update()` -> `PATCH /api/tasks/<id>/` -> `publish_board_event("task.updated")`.
7. **Manage Members:** `BoardMembersPage.tsx` -> `membersApi.add/updateMember/removeMember` -> `/api/boards/<id>/members/` -> `BoardMember` DB update + `publish_board_event("member.*")` + `revoke_user_board_subscription()` on removal.
