# Error Handling

> **Purpose:** Document how backend errors are raised and how the frontend extracts and displays them.

---

## 1. Backend
- DRF validation errors raise `rest_framework.exceptions.ValidationError` (`400 Bad Request`).
- Permission failures raise `PermissionDenied` (`403 Forbidden`) or return `404 Not Found` when filtered out of `get_queryset()` by `accessible_boards_qs()`.
- Revision conflicts raise `StaleBoardRevisionError` (`409 Conflict`, `code: "stale_revision"`).
- Note: Existing endpoints vary slightly between `{"detail": "..."}` (DRF standard) and `{"details": "..."}` (custom responses in `ColumnMoveApi`, `TaskMoveApi`, `BoardMemberApi`).

## 2. Frontend (`src/api/client.ts`)
- `isConflictError(error)` checks `axios.isAxiosError(error) && error.response?.status === 409`.
- `extractApiError(error, fallback)` checks `data.detail`, `data.details`, `data.message`, `data.non_field_errors[0]`, and the first value in `data`, falling back to `error.message` or `fallback`.
- `BoardWorkspacePage.tsx` (`handleMutationError`) invalidates `['board-detail', boardId]` on any mutation error and shows an info toast on `409` or an error toast otherwise.
