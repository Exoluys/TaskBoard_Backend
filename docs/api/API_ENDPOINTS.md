# API Endpoints Reference

> **Purpose:** Verified inventory of all REST endpoints in `taskboard_backend/`.

---

## 1. Accounts (`/api/accounts/`)
Source: `accounts/urls.py`, `accounts/views.py`, `accounts/serializers.py`

| Method | Path | Purpose | Request | Response |
|---|---|---|---|---|
| `POST` | `/api/accounts/register/` | Create user | `{email, first_name, last_name, password}` | `201`: `{id, email, first_name, last_name}` |
| `POST` | `/api/accounts/login/` | Authenticate & issue Knox token | `{email, password}` | `200`: `{success, message, token, user}` |
| `GET` | `/api/accounts/me/` | Current user profile | — | `200`: `{id, email, first_name, last_name}` |
| `POST` | `/api/accounts/logout/` | Revoke current Knox token | — | `200`: `{success, message}` |
| `POST` | `/api/accounts/password-reset/request/` | Request 6-digit email OTP (throttled, generic response) | `{email}` | `200`: `{details}` |
| `POST` | `/api/accounts/password-reset/verify/` | Verify 6-digit OTP (max 5 attempts, 5m expiry) | `{email, otp}` | `200`: `{reset_token}` |
| `POST` | `/api/accounts/password-reset/confirm/` | Reset password & revoke Knox tokens | `{email, reset_token, new_password}` | `200`: `{details}` |

---

## 2. Boards & Members (`/api/boards/`)
Source: `boards/urls.py`, `boards/views.py`, `boards/board_serializers.py`

| Method | Path | Purpose | Request | Response |
|---|---|---|---|---|
| `GET` | `/api/boards/` | List accessible boards | — | `200`: `Board[]` (`id, name, revision, role, is_owner, created_at, updated_at`) |
| `POST` | `/api/boards/` | Create board | `{name}` | `201`: `Board` |
| `GET` | `/api/boards/<pk>/` | Get board metadata | — | `200`: `Board` |
| `PATCH` / `PUT` | `/api/boards/<pk>/` | Rename board | `{name, expected_revision?}` | `200`: `Board` (emits `board.updated`) |
| `DELETE` | `/api/boards/<pk>/` | Delete board | — | `204` (emits `board.deleted`) |
| `GET` | `/api/boards/<pk>/details/` | Full board with nested columns & tasks | — | `200`: `BoardDetail` |
| `GET` | `/api/boards/<board>/members/` | List board members | — | `200`: `[{id, user, role}]` |
| `POST` | `/api/boards/<board>/members/` | Bulk add members | `{members: [{user, role}]}` | `201` (emits `member.added`) |
| `PATCH` | `/api/boards/<board>/members/` | Bulk update member roles | `{members: [{user, role}]}` | `200`: `{"details": "Update Successful"}` (emits `member.role_changed`) |
| `DELETE` | `/api/boards/<board>/members/` | Bulk remove members | `{members: [{user, role}]}` | `204` (emits `member.removed` + `access.revoked`) |
| `GET` | `/api/boards/<board>/members/<pk>/` | Get single member | — | `200`: `{id, user, role}` |
| `PATCH` / `PUT` | `/api/boards/<board>/members/<pk>/` | Update single member role | `{role}` | `200`: `{id, user, role}` (emits `member.role_changed`) |
| `DELETE` | `/api/boards/<board>/members/<pk>/` | Remove single member | — | `204` (emits `member.removed` + `access.revoked`) |
| `GET` / `POST` | `/api/boards/<board>/labels/` | List or create board label | `{name, color, expected_revision?}` | `200` / `201`: `Label` (emits `label.created`) |
| `PATCH` / `DELETE` | `/api/boards/<board>/labels/<pk>/` | Update or delete board label | `{name?, color?, expected_revision?}` | `200` / `204` (emits `label.updated` / `label.deleted`) |

---

## 3. Columns (`/api/columns/`)
Source: `columns/urls.py`, `columns/views.py`, `columns/column_seralizers.py`

| Method | Path | Purpose | Request | Response |
|---|---|---|---|---|
| `GET` | `/api/columns/` | List all columns across accessible boards | — | `200`: `Column[]` |
| `POST` | `/api/columns/` | Create column | `{board, name, expected_revision?}` | `201`: `Column` (emits `column.created`) |
| `GET` | `/api/columns/<pk>/` | Get column | — | `200`: `Column` |
| `PATCH` / `PUT` | `/api/columns/<pk>/` | Update column | `{name?, expected_revision?}` *(Bug: `board`/`position` also writable)* | `200`: `Column` (emits `column.updated`) |
| `DELETE` | `/api/columns/<pk>/` | Delete empty column | Header `X-Board-Revision?` | `204` or `400` if column has tasks (emits `column.deleted`) |
| `GET` | `/api/columns/<pk>/details/` | Get column with tasks | — | `200`: `ColumnDetail` |
| `PATCH` / `PUT` | `/api/columns/<pk>/move/` | Reorder column | `{position, expected_revision?}` | `200`: `{details, revision, column}` (emits `column.moved`) |

---

## 4. Tasks (`/api/tasks/`)
Source: `tasks/urls.py`, `tasks/views.py`, `tasks/task_serializers.py`

| Method | Path | Purpose | Request | Response |
|---|---|---|---|---|
| `GET` | `/api/tasks/` | List all tasks across accessible boards | — | `200`: `Task[]` |
| `POST` | `/api/tasks/` | Create task | `{column, title, description?, priority?, due_date?, expected_revision?}` | `201`: `Task` (emits `task.created`) |
| `GET` | `/api/tasks/<pk>/` | Get task | — | `200`: `Task` |
| `PATCH` / `PUT` | `/api/tasks/<pk>/` | Update task | `{title?, description?, priority?, due_date?, expected_revision?}` *(Bug: `column` also writable)* | `200`: `Task` (emits `task.updated`) |
| `DELETE` | `/api/tasks/<pk>/` | Delete task & shift positions | Header `X-Board-Revision?` | `204` (emits `task.deleted`) |
| `PATCH` / `PUT` | `/api/tasks/<pk>/move/` | Move/reorder task | `{column, position, expected_revision?}` | `200`: `{details, revision, task}` (emits `task.moved`) |
| `POST` | `/api/tasks/<pk>/complete/` | Mark task completed & move to bottom | `{expected_revision?}` | `200`: `{details, revision, task}` (emits `task.moved`) |
| `POST` | `/api/tasks/<pk>/restore/` | Restore completed task to active | `{expected_revision?}` | `200`: `{details, revision, task}` (emits `task.moved`) |
| `GET` | `/api/tasks/notifications/` | List current user's notifications | — | `200`: `Notification[]` |
| `POST` | `/api/tasks/notifications/<pk>/read/` | Mark notification as read | — | `200`: `Notification` |
| `POST` | `/api/tasks/notifications/read-all/` | Mark all unread notifications as read | — | `200`: `{updated}` |
| `GET` / `POST` | `/api/tasks/<task_id>/comments/` | List or create task comments | `{body, expected_revision?}` | `200` / `201`: `TaskComment` (emits `comment.created`) |
| `PATCH` / `DELETE` | `/api/tasks/<task_id>/comments/<pk>/` | Edit (author) or delete (author/owner) comment | `{body?, expected_revision?}` | `200` / `204` (emits `comment.updated` / `comment.deleted`) |
| `GET` | `/api/tasks/<task_id>/activity/` | List task activity timeline (newest-first) | — | `200`: `TaskActivity[]` |
