# Kanly Engineering Documentation

> **Purpose:** Single source of truth for the architecture, product status, engineering standards, database schema, API contracts, design system, and handoff procedures of **Kanly**.

---

## Mandatory Reading Order (Start Here)

Every developer and AI coding agent **must** read these documents in order before modifying any code:

1. [README.md](./README.md) — Documentation index and navigation
2. [PROJECT_OVERVIEW.md](./PROJECT_OVERVIEW.md) — What Kanly is, its stack, and high-level architecture
3. [PROJECT_STATUS.md](./PROJECT_STATUS.md) — Current implementation state, verified vs. unverified areas, and known issues
4. [handoff/AI_AGENT_INSTRUCTIONS.md](./handoff/AI_AGENT_INSTRUCTIONS.md) — Mandatory rules for AI coding agents

---

## Documentation Directory Map

### Root & Governance
- [PROJECT_OVERVIEW.md](./PROJECT_OVERVIEW.md) — Executive summary, verified tech stack, and system boundaries
- [PROJECT_STATUS.md](./PROJECT_STATUS.md) — Live implementation status across backend, frontend, real-time, and testing
- [CHANGELOG.md](./CHANGELOG.md) — Chronological record of meaningful changes
- [DECISIONS.md](./DECISIONS.md) — Architectural Decision Records (ADRs)

### Architecture (`architecture/`)
- [SYSTEM_ARCHITECTURE.md](./architecture/SYSTEM_ARCHITECTURE.md) — End-to-end topology and communication flows
- [FRONTEND_ARCHITECTURE.md](./architecture/FRONTEND_ARCHITECTURE.md) — Next.js App Router + TanStack Query + dnd-kit architecture
- [BACKEND_ARCHITECTURE.md](./architecture/BACKEND_ARCHITECTURE.md) — Django + DRF + Channels app structure
- [DATABASE_ARCHITECTURE.md](./architecture/DATABASE_ARCHITECTURE.md) — PostgreSQL + Django ORM data layer & locking strategy
- [AUTHENTICATION.md](./architecture/AUTHENTICATION.md) — Knox token auth for HTTP and WebSockets
- [AUTHORIZATION_AND_PERMISSIONS.md](./architecture/AUTHORIZATION_AND_PERMISSIONS.md) — Board RBAC (`owner`, `editor`, `viewer`) and known gaps
- [REALTIME_ARCHITECTURE.md](./architecture/REALTIME_ARCHITECTURE.md) — Django Channels WebSockets, board revisions, and client sync

### Product (`product/`)
- [PRODUCT_VISION.md](./product/PRODUCT_VISION.md) — Target market, positioning, and long-term direction
- [FEATURES.md](./product/FEATURES.md) — Feature catalog (implemented vs. planned)
- [FEATURE_STATUS.md](./product/FEATURE_STATUS.md) — Granular status matrix of every capability
- [USER_FLOWS.md](./product/USER_FLOWS.md) — End-to-end user journeys traced to code
- [ROADMAP.md](./product/ROADMAP.md) — Sequenced product and technical roadmap

### Engineering (`engineering/`)
- [CODING_STANDARDS.md](./engineering/CODING_STANDARDS.md) — Ponytail + Impeccable standards and code conventions
- [PROJECT_STRUCTURE.md](./engineering/PROJECT_STRUCTURE.md) — Repository layout and module responsibilities
- [API_CONVENTIONS.md](./engineering/API_CONVENTIONS.md) — REST patterns, serializers, and revision headers
- [ERROR_HANDLING.md](./engineering/ERROR_HANDLING.md) — Backend exceptions and frontend error extraction
- [STATE_MANAGEMENT.md](./engineering/STATE_MANAGEMENT.md) — TanStack Query keys, optimistic updates, and local storage
- [REALTIME_GUIDELINES.md](./engineering/REALTIME_GUIDELINES.md) — Rules for emitting and consuming board events
- [SECURITY_GUIDELINES.md](./engineering/SECURITY_GUIDELINES.md) — Auth, object-level permissions, and input validation
- [PERFORMANCE_GUIDELINES.md](./engineering/PERFORMANCE_GUIDELINES.md) — Query optimization, locking, and frontend rendering

### Database (`database/`)
- [DATABASE_SCHEMA.md](./database/DATABASE_SCHEMA.md) — Exact models, fields, types, constraints, and indexes
- [DATA_RELATIONSHIPS.md](./database/DATA_RELATIONSHIPS.md) — ER diagram, ownership, and cascade rules
- [MIGRATION_GUIDELINES.md](./database/MIGRATION_GUIDELINES.md) — Django migration workflow and safety rules

### API (`api/`)
- [API_OVERVIEW.md](./api/API_OVERVIEW.md) — Base URL, auth headers, content types, and conflict semantics
- [API_ENDPOINTS.md](./api/API_ENDPOINTS.md) — Complete endpoint reference with request/response contracts
- [API_AUTHORIZATION.md](./api/API_AUTHORIZATION.md) — Endpoint-by-endpoint permission matrix

### Design (`design/`)
- [DESIGN_SYSTEM.md](./design/DESIGN_SYSTEM.md) — Forest Minimal tokens, palette, typography, and shadows
- [UI_UX_GUIDELINES.md](./design/UI_UX_GUIDELINES.md) — Interaction, layout, responsive, and accessibility rules
- [COMPONENT_INVENTORY.md](./design/COMPONENT_INVENTORY.md) — Reusable UI primitives and Kanban components

### Testing (`testing/`)
- [TESTING_STRATEGY.md](./testing/TESTING_STRATEGY.md) — Backend and frontend testing approach
- [TEST_COVERAGE.md](./testing/TEST_COVERAGE.md) — Verified test files and uncovered gaps
- [SCENARIO_TESTING.md](./testing/SCENARIO_TESTING.md) — Multi-user RBAC and real-time sync scenarios
- [REGRESSION_CHECKLIST.md](./testing/REGRESSION_CHECKLIST.md) — Pre-merge verification checklist

### Deployment (`deployment/`)
- [ENVIRONMENT_SETUP.md](./deployment/ENVIRONMENT_SETUP.md) — Environment variables and `.env` configuration
- [LOCAL_DEVELOPMENT.md](./deployment/LOCAL_DEVELOPMENT.md) — Running PostgreSQL, Daphne/Django, and Next.js locally
- [DEPLOYMENT_GUIDE.md](./deployment/DEPLOYMENT_GUIDE.md) — Production architecture (Vercel + ASGI/Daphne + Redis)
- [PRODUCTION_CHECKLIST.md](./deployment/PRODUCTION_CHECKLIST.md) — Pre-launch security and infra checklist

### Audits (`audits/`)
- [INITIAL_PRODUCT_AUDIT.md](./audits/INITIAL_PRODUCT_AUDIT.md) — Product capability baseline and UX gaps
- [TECHNICAL_GAP_ANALYSIS.md](./audits/TECHNICAL_GAP_ANALYSIS.md) — Deep-dive architecture, DB, API, and sync gap analysis
- [SECURITY_AUDIT.md](./audits/SECURITY_AUDIT.md) — Verified vulnerabilities and hardening priorities
- [TECHNICAL_DEBT.md](./audits/TECHNICAL_DEBT.md) — Codebase debt, stale artifacts, and cleanup targets

### Handoff (`handoff/`)
- [AI_AGENT_INSTRUCTIONS.md](./handoff/AI_AGENT_INSTRUCTIONS.md) — Mandatory rules for AI assistants
- [DEVELOPER_ONBOARDING.md](./handoff/DEVELOPER_ONBOARDING.md) — Step-by-step onboarding guide
- [CURRENT_WORK.md](./handoff/CURRENT_WORK.md) — Current phase, active work, and blockers
- [NEXT_STEPS.md](./handoff/NEXT_STEPS.md) — Prioritized backlog and pending architectural decisions

---

## Ground Truth Policy

- **Source code is authoritative:** If any document in `docs/` conflicts with the source code in `taskboard_backend/` or `taskboard_frontend/`, treat the source code as evidence of current behavior, flag the discrepancy, and update the documentation once the intended behavior is confirmed.
- **No fabricated implementation:** Planned or recommended features are explicitly labeled as **Planned** or **Recommended** and never presented as implemented.
