# Environment Setup

> **Purpose:** Document all environment variables used by `taskboard_backend` and `taskboard_frontend`.

---

## 1. Backend (`taskboard_backend/.env` & `.env.example`)
Parsed via `python-decouple` in `backend/settings.py`:

| Variable | Required | Default in `settings.py` | Description |
|---|---|---|---|
| `DATABASE_URL` | **Yes** | *(none — raises if missing)* | PostgreSQL URI, e.g. `postgresql://postgres:postgres@localhost:5432/taskboard_db` |
| `SECRET_KEY` | Prod | `django-insecure-...` | Django cryptographic signing key |
| `DEBUG` | No | `True` | Boolean (`True`/`False`) |
| `ALLOWED_HOSTS` | Prod | `127.0.0.1,localhost` | Comma-separated hostnames |
| `CORS_ALLOWED_ORIGINS` | No | `http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173,http://127.0.0.1:5174` | Comma-separated allowed frontend origins |

## 2. Frontend (`taskboard_frontend/.env`)
| Variable | Required | Default in `src/api/client.ts` | Description |
|---|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | No | `http://127.0.0.1:8000` | Backend HTTP base URL (also converted to `ws://`/`wss://` for WebSockets) |
