# Production Checklist

> **Purpose:** Mandatory verification before deploying Kanly to a live environment.

---

- [ ] `DEBUG=False` and strong unique `SECRET_KEY` set via environment variables.
- [ ] `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` restricted to production domains.
- [ ] `CHANNEL_LAYERS` switched from `InMemoryChannelLayer` to Redis (`channels_redis`).
- [ ] Cross-board `PATCH` authorization bugs in `TaskSerializer` and `ColumnSerializer` fixed.
- [ ] PostgreSQL backups and TLS (`https://` / `wss://`) enabled.
- [ ] `REST_KNOX` token expiry and cleanup policy reviewed.
- [ ] All backend tests (`python manage.py test`) and frontend build (`npm run build`) passing.
