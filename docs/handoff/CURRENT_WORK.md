# Current Work

> **Purpose:** Track the active development phase, completed work, open issues, and blockers.

---

- **Current Phase:** Task Description Rich-Text Upgrade Complete (Ready for Phase 1 Hardening)
- **Active Task:** Upgraded task descriptions to Tiptap rich-text with backend sanitization, plain-text backward compatibility, and real-time draft preservation (2026-12-10).
- **Completed Work:**
  - Full codebase inspection & permanent `docs/` engineering documentation system created.
  - Rich-text task description editor (`RichTextEditor.tsx`), `richText.ts` helpers, `TaskCard.tsx` preview, and `TaskDetailDrawer.tsx` unsaved-edit preservation implemented.
  - Backend allowlist sanitization (`tasks/rich_text.py`) and `TaskRichTextDescriptionTests` (`tasks/tests.py`) added.
  - Frontend tests (`vitest`: 7/7 passed), `npm run build` (exit 0, `RichTextEditor` lazy-loaded), `npm run lint` (exit 0), `manage.py check` (0 issues), and full Django test suite (`manage.py test`: 16/16 passed against PostgreSQL) verified.
- **Outstanding Issues:**
  - Cross-board `PATCH` authorization bugs in `TaskDetailApi` / `TaskSerializer` and `ColumnDetailApi` / `ColumnSerializer`.
  - `boardSync.ts` silent event-gap loss when `event.revision > board.revision + 1`.
  - `BoardsPage.tsx` N+1 member queries and outdated notice in `BoardMembersPage.tsx`.
- **Blockers / Unverified:**
  - Architectural decisions pending for Workspaces, Redis deployment, and attachment storage.
