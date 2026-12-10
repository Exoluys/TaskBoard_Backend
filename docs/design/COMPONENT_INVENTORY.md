# Component Inventory

> **Purpose:** Catalog of all reusable UI and Kanban components in `taskboard_frontend/src/components/`.

---

## 1. Layout & Navigation (`src/components/`)
- **`AppShell.tsx`:** Page wrapper with `Sidebar`, responsive top bar, mobile drawer trigger, and shared Create Board `Modal`.
- **`Sidebar.tsx`:** Collapsible navigation (`Dashboard`, `Boards`, `Account`), live board list from `['boards']` query, create-board trigger, and current user summary.

## 2. UI Primitives (`src/components/ui/Primitives.tsx`)
- **`PriorityBadge`:** Renders `low` | `medium` | `high` | `urgent` pill using semantic priority CSS tokens.
- **`MemberAvatar`:** Circular initials badge (`--sage-soft` background, `--forest` text).
- **`EmptyState`:** Dashed-border placeholder with title, description, and optional action button.
- **`ErrorState`:** `role="alert"` banner with urgent-semantic styling and optional `Try again` button.
- **`Modal`:** Centered dialog with `Escape` handler, backdrop click-to-close, and header/close button.
- **`Drawer`:** Right-side slide-over (`width = 480`) with `--shadow-drawer` and `Escape` handler.
- **`DropdownMenu`** & **`ConfirmDialog`** (also exported from `Primitives.tsx`).
- **`Icons.tsx`:** Inline SVG icon components (`HomeIcon`, `BoardsIcon`, `SettingsIcon`, `PlusIcon`, `SearchIcon`, `TrashIcon`, `UsersIcon`, `CalendarIcon`, `GripVerticalIcon`, `MoreHorizontalIcon`, `CloseIcon`, etc.).

## 3. Kanban Components (`src/components/kanban/`)
- **`SortableColumn.tsx`:** `--kanban-col-width`-wide (`344px` desktop) sortable column with drag handle (`GripVerticalIcon`), task count badge, dropdown menu, task list, and footer slot.
- **`SortableTaskCard.tsx`:** `useSortable` wrapper around `TaskCard`.
- **`TaskCard.tsx`:** Displays title, read-only `RichTextPreview`, `PriorityBadge`, and formatted `due_date`, growing naturally with description height.
- **`RichTextPreview.tsx`:** Pure React read-only renderer for sanitized Tiptap JSON and legacy plain-text descriptions.
- **`TaskDetailDrawer.tsx`:** Right-side `Drawer` containing `TaskDetailForm` (title, description, priority, due date, column selector, delete confirmation).
- **`dndIds.ts`:** Helpers `colDndId(id)` (`col-<id>`) and `taskDndId(id)` (`task-<id>`).
