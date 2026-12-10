# Current Work

> **Purpose:** Track the active development phase, completed work, open issues, and blockers.

---

- **Current Phase:** Next.js App Router Migration Complete (Ready for Manual Browser QA & Phase 1 Hardening)
- **Active Task:** Migrated `taskboard_frontend` from Vite + TanStack Router to Next.js `^16.5.1` App Router + TanStack Query on branch `migrate/nextjs-app-router` (2026-12-10).
- **Completed Work:**
  - Full codebase inspection & permanent `docs/` engineering documentation system created.
  - Rich-text task description editor (`RichTextEditor.tsx`), `richText.ts` helpers, `TaskCard.tsx` preview, and `TaskDetailDrawer.tsx` unsaved-edit preservation implemented.
  - Backend allowlist sanitization (`tasks/rich_text.py`) and `TaskRichTextDescriptionTests` (`tasks/tests.py`) added.
  - Migrated all 8 routes to Next.js App Router (`src/app/`), added hydration-safe `RequireAuth`/`RequireGuest` guards (`src/components/AuthGuard.tsx`), `Providers.tsx`, and `vitest.config.ts`.
  - Frontend tests (`vitest`: 14/14 passed), `npm run build` (`next build --webpack`, all 8 routes), `npm run lint` (0 errors), `npx tsc --noEmit` (0 errors), and `manage.py check` (0 issues) verified.
- **Outstanding Issues:**
  - Cross-board `PATCH` authorization bugs in `TaskDetailApi` / `TaskSerializer` and `ColumnDetailApi` / `ColumnSerializer`.
  - `boardSync.ts` silent event-gap loss when `event.revision > board.revision + 1`.
  - `BoardsPage.tsx` N+1 member queries and outdated notice in `BoardMembersPage.tsx`.
- **Blockers / Unverified:**
  - Architectural decisions pending for Workspaces, Redis deployment, and attachment storage.
