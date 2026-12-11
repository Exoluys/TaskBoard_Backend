# Database Schema

> **Purpose:** Authoritative reference of all existing Django models, fields, types, constraints, and indexes in `taskboard_backend/`.

---

## 1. `accounts.CustomUser`
**Source:** `taskboard_backend/accounts/models.py`

| Field | Type | Constraints / Nullability / Default |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `email` | `EmailField` | `unique=True`, `USERNAME_FIELD` |
| `first_name` | `CharField(max_length=225)` | Required in serializer; `""` if omitted in manager |
| `last_name` | `CharField(max_length=225)` | Required in serializer; `""` if omitted in manager |
| `password` | `CharField(max_length=128)` | Hashed via `AbstractBaseUser` |
| `is_active` | `BooleanField` | `default=True` |
| `is_staff` | `BooleanField` | `default=False` |
| `is_superuser` | `BooleanField` | `PermissionsMixin` |
| `last_login` | `DateTimeField` | `null=True, blank=True` |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

---

## 2. `boards.Board`
**Source:** `taskboard_backend/boards/models.py`

| Field | Type | Constraints / Nullability / Default |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `user` | `ForeignKey(AUTH_USER_MODEL)` | `on_delete=CASCADE`, `related_name="boards"` |
| `name` | `CharField(max_length=225)` | Required |
| `revision` | `PositiveIntegerField` | `default=1` (added in `0002_board_revision.py`) |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

---

## 3. `boards.BoardMember`
**Source:** `taskboard_backend/boards/models.py`

| Field | Type | Constraints / Nullability / Default |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `board` | `ForeignKey(Board)` | `on_delete=CASCADE`, `related_name="members"` |
| `user` | `ForeignKey(AUTH_USER_MODEL)` | `on_delete=CASCADE` |
| `role` | `CharField(max_length=10)` | Choices: `("editor", "Editor")`, `("viewer", "Viewer")`; `default="viewer"` |

**Meta Constraints:** `UniqueConstraint(fields=["board", "user"], name="unique_board_member")`.

---

## 4. `columns.Column`
**Source:** `taskboard_backend/columns/models.py`

| Field | Type | Constraints / Nullability / Default |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `board` | `ForeignKey(Board)` | `on_delete=CASCADE`, `related_name="columns"` |
| `name` | `CharField(max_length=100)` | Required |
| `position` | `PositiveIntegerField` | `default=0`, `db_index=True` |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

**Meta:** `ordering = ["position"]`.

---

## 5. `tasks.Task`
**Source:** `taskboard_backend/tasks/models.py`

| Field | Type | Constraints / Nullability / Default |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `column` | `ForeignKey(Column)` | `on_delete=CASCADE`, `related_name="tasks"` |
| `position` | `PositiveIntegerField` | `default=0`, `db_index=True` |
| `title` | `CharField(max_length=225)` | Required |
| `description` | `TextField` | `blank=True` |
| `priority` | `CharField(max_length=20)` | Choices: `low`, `medium`, `high`, `urgent`; `default="low"` |
| `due_date` | `DateTimeField` | `null=True, blank=True` |
| `is_completed` | `BooleanField` | `default=False`, `db_index=True` |
| `completed_at` | `DateTimeField` | `null=True, blank=True` |
| `assignees` | `ManyToManyField(AUTH_USER_MODEL)` | `blank=True`, `related_name="assigned_tasks"` (`0009`) |
| `created_by` | `ForeignKey(AUTH_USER_MODEL)` | `on_delete=SET_NULL`, `null=True, blank=True`, `related_name="created_tasks"` (`0008`) |
| `labels` | `ManyToManyField(boards.Label)` | `blank=True`, `related_name="tasks"` (`0004_task_labels`) |
| `created_at` | `DateTimeField` | `auto_now_add=True` |
| `updated_at` | `DateTimeField` | `auto_now=True` |

**Meta:** `ordering = ["position"]`.

---

## 6. Third-Party Tables
- `knox.AuthToken` (`django-rest-knox`): Token digest, `token_key`, `user` FK, `created`, `expiry`.
- Standard Django auth/admin/contenttypes/sessions tables.
