# Initial Product Audit

> **Purpose:** Record Kanly's product capability baseline and user-facing gaps.

---

## 1. Strengths
- Cohesive **Forest Minimal** visual identity (`src/index.css`) with calm, distraction-free Kanban workspace.
- Functional core loop: register/login, create boards, add columns/tasks, drag-and-drop reordering, task detail drawer, and live WebSocket updates.
- Role-based board sharing (`owner`, `editor`, `viewer`) enforced on both backend and frontend UI (`canEdit`, `isOwner`).

## 2. Product & UX Gaps
- **Member Onboarding Friction:** `BoardMembersPage.tsx` requires knowing a collaborator's numeric `User ID` and displays member IDs instead of names/emails.
- **No Collaborative Task Context:** Tasks lack assignees, comments, labels, checklists/subtasks, attachments, and activity history.
- **Account Self-Service:** Profile fields on `AccountSettingsPage.tsx` are read-only, and "Forgot password?" on `LoginPage.tsx` is a static note.
- **Outdated UI Copy:** `BoardMembersPage.tsx` still displays a notice stating column/task checks are owner-only, even though `editor`/`viewer` RBAC is active.
