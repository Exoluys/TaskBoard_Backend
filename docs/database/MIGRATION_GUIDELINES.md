# Migration Guidelines

> **Purpose:** Rules for creating, reviewing, and applying Django schema migrations safely in Kanly.

---

## 1. Existing Migration Baseline

- `accounts/migrations/0001_initial.py`
- `boards/migrations/0001_initial.py`, `0002_board_revision.py`
- `columns/migrations/0001_initial.py`
- `tasks/migrations/0001_initial.py`

---

## 2. Rules for Future Migrations

1. **Always inspect generated migrations** (`python manage.py makemigrations`) before committing.
2. **Never edit applied migrations** once merged or applied to shared environments.
3. **Group related schema changes** into cohesive migrations rather than creating one migration per field during a single feature PR.
4. **Backward-compatible rollouts:**
   - Add new FKs (e.g., `Task.assignee`, `Task.created_by`) as `null=True, blank=True` first.
   - Backfill data via `RunPython` before adding `NOT NULL` or `UniqueConstraint` constraints.
5. **Update documentation:** Any migration must update `docs/database/DATABASE_SCHEMA.md` and `docs/database/DATA_RELATIONSHIPS.md`.
