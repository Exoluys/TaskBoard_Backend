# Local Development

> **Purpose:** Exact commands to run Kanly locally.

---

## 1. Backend (`taskboard_backend/`)
1. Ensure PostgreSQL is running and `DATABASE_URL` in `taskboard_backend/.env` points to an existing database (e.g. `taskboard_db`).
2. Activate your Python virtual environment and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Apply migrations:
   ```bash
   python manage.py migrate
   ```
4. Start the ASGI server (Daphne is configured via `INSTALLED_APPS`, so `runserver` serves both HTTP and WebSockets):
   ```bash
   python manage.py runserver
   ```
   *(Or run `daphne -b 127.0.0.1 -p 8000 backend.asgi:application` directly.)*

## 2. Frontend (`taskboard_frontend/`)
1. Install dependencies:
   ```bash
   npm install
   ```
2. Start Next.js dev server (default `http://localhost:3000`):
   ```bash
   npm run dev
   ```
