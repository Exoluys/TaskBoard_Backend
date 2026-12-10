# Regression Checklist

> **Purpose:** Pre-merge verification checklist for any PR touching Kanly.

---

- [ ] Backend tests pass: `python manage.py test` (from `taskboard_backend/`).
- [ ] Frontend typecheck & build pass: `npm run build` (from `taskboard_frontend/`).
- [ ] Frontend lint passes: `npm run lint` (from `taskboard_frontend/`).
- [ ] New endpoints enforce `IsAuthenticated` and board role checks (`owner`/`editor`/`viewer`), including destination resources.
- [ ] New mutations wrap DB writes in `@transaction.atomic`, call `lock_and_bump_board()`, and emit post-commit WS events.
- [ ] UI changes adhere to Forest Minimal tokens (`src/index.css`) and work on desktop and mobile widths.
- [ ] Relevant `docs/` files updated (`PROJECT_STATUS.md`, `CHANGELOG.md`, `API_ENDPOINTS.md`, `DATABASE_SCHEMA.md`, etc.).
