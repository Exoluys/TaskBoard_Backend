# AI Agent Instructions (Mandatory)

> **Purpose:** Non-negotiable operating manual for all AI coding agents (Antigravity, Cursor, Copilot, etc.) working on Kanly. Read this completely before making any plan or code edit.

---

## 1. Mandatory Pre-Work Reading Checklist

Before proposing or making **any** code changes, you **MUST** read:

1. [docs/README.md](../README.md)
2. [docs/PROJECT_OVERVIEW.md](../PROJECT_OVERVIEW.md)
3. [docs/PROJECT_STATUS.md](../PROJECT_STATUS.md)
4. [docs/handoff/AI_AGENT_INSTRUCTIONS.md](./AI_AGENT_INSTRUCTIONS.md) (this file)
5. The relevant subsystem documentation for your task:
   - **Backend / API work:** `docs/architecture/BACKEND_ARCHITECTURE.md`, `docs/api/API_ENDPOINTS.md`, `docs/api/API_AUTHORIZATION.md`, `docs/engineering/API_CONVENTIONS.md`
   - **Database / Migrations:** `docs/database/DATABASE_SCHEMA.md`, `docs/database/DATA_RELATIONSHIPS.md`, `docs/database/MIGRATION_GUIDELINES.md`
   - **Real-time / Sync:** `docs/architecture/REALTIME_ARCHITECTURE.md`, `docs/engineering/REALTIME_GUIDELINES.md`
   - **Frontend / UI:** `docs/architecture/FRONTEND_ARCHITECTURE.md`, `docs/engineering/STATE_MANAGEMENT.md`, `docs/design/DESIGN_SYSTEM.md`, `docs/design/UI_UX_GUIDELINES.md`, `docs/design/COMPONENT_INVENTORY.md`
6. Inspect the **actual source files** you will touch and all their callers/consumers before editing.
7. Identify existing API contracts, permission checks, and real-time events that must be preserved.
8. Identify required tests **before** writing implementation code.

---

## 2. Governing Engineering & Design Philosophies

Per [AGENTS.md](../../AGENTS.md), two philosophies govern all work:
- **Ponytail (Engineering):** Write the smallest complete change that solves the actual problem. Reuse existing helpers, permissions, and serializers. Avoid speculative abstractions, wrappers, and unnecessary dependencies.
- **Impeccable (Design):** Preserve the **Forest Minimal** design system (`src/index.css`, `src/components/ui/Primitives.tsx`). Never introduce generic SaaS gradients, heavy shadows, or unrequested visual noise.

---

## 3. Rules During Implementation

- **Follow the documented architecture:** Keep DRF views/serializers/permissions in their respective Django apps (`accounts`, `boards`, `columns`, `tasks`), Next.js App Router pages in `taskboard_frontend/src/app/`, and client views/hooks/components in `taskboard_frontend/src/`. Do not reintroduce Vite application routing or TanStack Router.
- **Do not bypass authorization checks:** Every board, column, task, or nested resource endpoint must verify `IsAuthenticated` and board role (`can_view_board`, `can_edit_board`, or `can_manage_board` in `boards/permissions.py`), including **destination** objects on moves/reassignments.
- **Do not break existing API contracts** without explicit user approval.
- **Consider multi-user concurrency:**
  - Wrap board/column/task mutations in `@transaction.atomic`.
  - Lock the parent `Board` via `lock_and_bump_board()` before modifying ordered positions or board-scoped state.
  - Emit WebSocket events via `publish_board_event()` (which uses `transaction.on_commit()`).
  - Never wipe unsaved frontend form state on incoming WebSocket events.
- **Do not modify unrelated functionality** or install unrequested packages.
- **Inspect the existing stack before recommending or installing testing tools:** Always read `taskboard_frontend/package.json` and `taskboard_backend/requirements.txt` first. Never assume a framework (such as Next.js vs. Vite) or install a second test runner (e.g. Jest when Vitest is already configured) without checking compatibility and existing `devDependencies`.
- **Write and run tests:** Add tests for any non-trivial logic, permission boundary, or bug fix. Run the affected test suite and report exact results. **Never claim tests passed unless you actually executed them.**

---

## 4. Mandatory Post-Implementation Documentation Updates

Documentation is part of every deliverable. After any meaningful change, update:

| Change Type | Required Documentation Updates |
|---|---|
| Any code change | `docs/PROJECT_STATUS.md`, `docs/CHANGELOG.md` |
| Feature added/changed/fixed | `docs/product/FEATURE_STATUS.md`, `docs/product/FEATURES.md` |
| Endpoint added/modified | `docs/api/API_ENDPOINTS.md`, `docs/api/API_AUTHORIZATION.md` |
| Model or migration added | `docs/database/DATABASE_SCHEMA.md`, `docs/database/DATA_RELATIONSHIPS.md` |
| Architecture / sync / auth change | Relevant file in `docs/architecture/` + `docs/DECISIONS.md` |
| Priorities / blockers changed | `docs/handoff/CURRENT_WORK.md`, `docs/handoff/NEXT_STEPS.md` |

In your final response (and `CHANGELOG.md` / `CURRENT_WORK.md` as appropriate), record:
- What changed and why
- Files affected
- Database and API changes (if any)
- Tests actually executed and their exact outcomes
- Known limitations, skipped checks, and remaining work

---

## 5. Conflict & Discrepancy Handling

If documentation in `docs/` conflicts with the actual source code:
1. Treat the **actual source code** as evidence of current behavior.
2. Identify and document the discrepancy clearly.
3. Do **not** silently guess which behavior is intended.
4. Ask the user for clarification if the discrepancy affects your implementation.
5. Update the documentation once the intended behavior is confirmed.

If a user request conflicts with an existing ADR in `docs/DECISIONS.md` or breaks backward compatibility, explain the conflict and trade-offs before proceeding.
