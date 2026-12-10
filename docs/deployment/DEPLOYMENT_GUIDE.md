# Deployment Guide

> **Purpose:** Document existing deployment configuration and production requirements.

---

## 1. Frontend
- Deployed as a **Next.js App Router** application on **Vercel** (auto-detected; no SPA `vercel.json` rewrite needed).
- Build command: `npm run build` (`next build --webpack`), start command: `npm start` (`next start`).
- Set `NEXT_PUBLIC_API_BASE_URL` to the production HTTPS backend URL (WebSocket URL is derived automatically as `wss://`).

## 2. Backend
- Must run as an **ASGI** server (`daphne backend.asgi:application` or `uvicorn`), **not** WSGI, because WebSockets (`boards.routing.websocket_urlpatterns`) require ASGI.
- **Required Before Multi-Worker Production:** Replace `InMemoryChannelLayer` in `backend/settings.py` with `channels_redis.core.RedisChannelLayer` backed by Redis.
- Configure `CORS_ALLOWED_ORIGINS` and `ALLOWED_HOSTS` for the production frontend and backend domains.
