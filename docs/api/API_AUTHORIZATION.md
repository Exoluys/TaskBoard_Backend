# API Authorization Matrix

> **Purpose:** Endpoint-level permission requirements verified from `boards/permissions.py` and view classes.

---

| Endpoint Group | Unauthenticated | Non-Member | `viewer` | `editor` | `owner` |
|---|---|---|---|---|---|
| `/api/accounts/register/`, `login/` | Allow | Allow | Allow | Allow | Allow |
| `/api/accounts/me/`, `logout/` | `401` | Allow (self) | Allow (self) | Allow (self) | Allow (self) |
| `GET /api/boards/` | `401` | Empty / own only | Read | Read | Read |
| `POST /api/boards/` | `401` | Create own | Create own | Create own | Create own |
| `GET /api/boards/<pk>/`, `details/` | `401` | `404` | Read | Read | Read |
| `PATCH/DELETE /api/boards/<pk>/` | `401` | `404` | `403` | `403` | Allow |
| `/api/boards/<id>/members/*` (all methods) | `401` | `403` / `404` | `403` | `403` | Allow |
| `GET /api/columns/*`, `GET /api/tasks/*` | `401` | `404` | Read | Read | Read |
| `POST/PATCH/DELETE /api/columns/*`, `move/` | `401` | `403` / `404` | `403` | Allow* | Allow* |
| `POST/PATCH/DELETE /api/tasks/*`, `move/` | `401` | `403` / `404` | `403` | Allow* | Allow* |

*\*Known Gap:* `PATCH /api/tasks/<pk>/` (`TaskDetailApi`) and `PATCH /api/columns/<pk>/` (`ColumnDetailApi`) do **not** validate destination board permissions when `column` or `board` is included in the payload. See [../audits/SECURITY_AUDIT.md](../audits/SECURITY_AUDIT.md).
