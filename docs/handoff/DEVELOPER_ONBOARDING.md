# Developer Onboarding

> **Purpose:** Fast-track guide for new engineers joining Kanly.

---

## 1. Required Reading
1. [../README.md](../README.md)
2. [../PROJECT_OVERVIEW.md](../PROJECT_OVERVIEW.md)
3. [../PROJECT_STATUS.md](../PROJECT_STATUS.md)
4. [./AI_AGENT_INSTRUCTIONS.md](./AI_AGENT_INSTRUCTIONS.md)

## 2. Local Setup
Follow [../deployment/LOCAL_DEVELOPMENT.md](../deployment/LOCAL_DEVELOPMENT.md) and [../deployment/ENVIRONMENT_SETUP.md](../deployment/ENVIRONMENT_SETUP.md) to configure PostgreSQL, run migrations, start Daphne/Django (`python manage.py runserver`), and start Next.js (`npm run dev`).

## 3. Key Entry Points to Inspect First
- **Backend:** `backend/settings.py`, `backend/asgi.py`, `boards/permissions.py`, `boards/realtime.py`, `boards/consumers.py`.
- **Frontend:** `src/app/layout.tsx`, `src/components/Providers.tsx`, `src/components/AuthGuard.tsx`, `src/api/client.ts`, `src/api/endpoints.ts`, `src/hooks/useBoardRealtime.ts`, `src/lib/boardSync.ts`, `src/views/boards/BoardWorkspacePage.tsx`.
