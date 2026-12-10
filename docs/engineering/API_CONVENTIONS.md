# API Conventions

> **Purpose:** Standards for designing and modifying DRF serializers, views, and frontend API wrappers.

---

## 1. URLs & Methods
- Resource collections: `/api/<app>/` (`GET` list, `POST` create).
- Resource detail: `/api/<app>/<pk>/` (`GET`, `PATCH`, `DELETE`).
- Nested details: `/api/boards/<pk>/details/`, `/api/columns/<pk>/details/`.
- Reordering: `PATCH /api/columns/<pk>/move/` and `PATCH /api/tasks/<pk>/move/`.

## 2. Serializers
- Explicitly list `read_only_fields` (especially `id`, `created_at`, `updated_at`, and immutable parent FKs like `board` on `ColumnSerializer` and `column` on `TaskSerializer` unless cross-resource moves are explicitly authorized).
- Never use `fields = "__all__"` without auditing every writable field for privilege escalation.

## 3. Revision Header & Payload
- Pass `expected_revision` in the JSON body for `POST`/`PATCH`, and `X-Board-Revision` header for `DELETE` (`revisionHeaders()` in `src/api/endpoints.ts`).
