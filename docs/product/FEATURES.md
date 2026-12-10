# Features Catalog

> **Purpose:** Clear separation between existing implemented features and planned capabilities.

---

## 1. Implemented Features (Verified in Code)
- **Email Authentication:** Register, login, logout, and current-user retrieval via Knox tokens.
- **Board Management:** Create, list, search (client-side), rename, and delete boards; track recently accessed boards in `localStorage`.
- **Board Sharing & RBAC:** Owner can add/update/remove board members (`editor` or `viewer`). Viewers are read-only; editors can manage columns and tasks; owners manage board settings and members.
- **Kanban Columns:** Create, rename, reorder (drag-and-drop), and delete empty columns.
- **Kanban Tasks:** Create, edit (title, description, priority, due date, column), drag-and-drop within/across columns, and delete tasks.
- **Real-Time Collaboration:** Live WebSocket updates for board/column/task/member changes and instant access revocation.

## 2. Partially Implemented / Broken Features
- **Member Management UX:** Works via numeric User ID only; no user search or email display.
- **Concurrent Task Editing:** `TaskDetailDrawer` loses unsaved edits if a collaborator updates the same task while the drawer is open.
- **Password Recovery & Profile Editing:** "Forgot password?" shows a static note; Account Settings is read-only.

## 3. Planned Features (Not Implemented)
- Task assignees & creator attribution
- Task comments, checklists/subtasks, labels, and file attachments
- Task/board activity history & in-app notifications
- Email-based board invitations & user search
- Workspaces / organizations & custom roles
