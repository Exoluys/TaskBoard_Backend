# Coding Standards

> **Purpose:** Engineering conventions for Python/Django and TypeScript/React in Kanly, aligned with `AGENTS.md` (Ponytail + Impeccable).

---

## 1. Core Principles
- **Smallest Complete Change:** Reuse existing helpers (`boards/permissions.py`, `boards/realtime.py`, `src/api/client.ts`, `src/components/ui/Primitives.tsx`) before creating new abstractions.
- **No Unnecessary Dependencies:** Do not add packages for trivial logic.
- **Preserve Guarantees:** Never weaken auth, RBAC, input validation, or transaction locking.

## 2. Backend (Python / Django)
- **Apps:** Organize by domain (`accounts`, `boards`, `columns`, `tasks`).
- **Views:** Use DRF generic views (`ListCreateAPIView`, `RetrieveUpdateDestroyAPIView`, `GenericAPIView`).
- **Typing:** Use Python 3.10+ union type hints (`int | None`, `str | None`) as seen in `boards/permissions.py` and `boards/realtime.py`.
- **Transactions:** Decorate all multi-step mutations with `@transaction.atomic` and lock the parent `Board` via `lock_and_bump_board()`.

## 3. Frontend (TypeScript / React)
- **Strict TypeScript:** All API models and WS events live in `src/types/api.ts`.
- **Path Aliases:** Use `@/` mapped to `./src` (`tsconfig.json` & `vitest.config.ts`).
- **API Calls:** Route all HTTP requests through `apiClient` (`src/api/client.ts`) and typed wrappers in `src/api/endpoints.ts`.
- **Styling:** Use CSS custom properties and utility classes from `src/index.css` rather than introducing ad-hoc color values.
