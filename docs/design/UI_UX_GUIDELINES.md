# UI & UX Guidelines

> **Purpose:** Interaction, layout, responsive, and accessibility standards observed in Kanly's frontend.

---

## 1. Layout & Navigation
- **App Shell (`.app-shell`, `AppShell.tsx`):** Persistent collapsible left `Sidebar` (`244px` expanded, `64px` collapsed; mobile slide-over drawer) + sticky `56px` `.app-topbar` + `.page-container` (`max-width: 1320px`).
- **Responsive Breakpoints (`src/index.css`):** Padding adapts at `max-width: 768px` and `max-width: 520px`. Kanban columns scroll horizontally using `--kanban-col-width` (`344px` on desktop; `min(320px, calc(100vw - 2.5rem))` at `max-width: 520px`) and cards expand vertically to display full rich-text descriptions.

## 2. Forms & Controls
- **Buttons:** `.btn` paired with `.btn-sm` (`32px`), `.btn-md` (`38px`), `.btn-lg` (`42px`) and variants `.btn-primary`, `.btn-secondary`, `.btn-ghost`, `.btn-danger`.
- **Inputs:** `.field-label` (`0.75rem`, weight 600) above `.input-base` (`38px`) or `.textarea-base` (`min-height: 96px`). Focus uses `--moss` border and `rgba(130, 151, 119, 0.18)` ring.

## 3. Drag-and-Drop & Motion
- **dnd-kit (`BoardWorkspacePage.tsx`):** `PointerSensor` with `6px` activation distance + `KeyboardSensor` for keyboard reordering.
- **Visual Feedback:** Placeholder cards use dashed `--border-strong` on `--surface-secondary`; drag overlay scales to `1.02` with elevated shadow; drop-highlighted columns use `rgba(230, 235, 221, 0.55)`.
- **Reduced Motion:** `@media (prefers-reduced-motion: reduce)` in `src/index.css` collapses all animations and transitions to `0.01ms`.

## 4. Accessibility
- Semantic landmarks (`<aside>`, `<header>`, `<main>`, `<nav>`, `<article>`, `<section>`).
- `:focus-visible` uses `2px solid var(--moss)` with `2px` offset.
- Modals and Drawers bind `Escape` key closing and `role="dialog"` / `aria-modal="true"`.
