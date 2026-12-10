# Backend Architecture

> **Purpose:** Document the Django + DRF + Channels backend in `taskboard_backend/`.

---

## 1. Application Structure

`taskboard_backend/backend/urls.py` routes to four domain apps plus Django Admin:
- `/admin/` -> Django Admin
- `/api/accounts/` -> `accounts.urls` (`CustomUser`, Knox token lifecycle)
- `/api/boards/` -> `boards.urls` (`Board`, `BoardMember`, board details)
- `/api/columns/` -> `columns.urls` (`Column` CRUD & move)
- `/api/tasks/` -> `tasks.urls` (`Task` CRUD & move)
- `ws/boards/<board_id>/` -> `boards.routing.websocket_urlpatterns` (`BoardConsumer`)

---

## 2. Layering Pattern

The backend uses standard DRF class-based generic views (`ListCreateAPIView`, `RetrieveUpdateDestroyAPIView`, `RetrieveUpdateAPIView`, `GenericAPIView`) with serializers directly handling validation and views handling transactions, locking, and event publishing. There is no separate `services/` layer; shared concurrency and broadcast helpers live in `boards/realtime.py` and shared RBAC helpers live in `boards/permissions.py`.

---

## 3. Entry Points

- **ASGI (`backend/asgi.py`):** `ProtocolTypeRouter` routing `"http"` to `get_asgi_application()` and `"websocket"` to `KnoxTokenAuthMiddleware(URLRouter(websocket_urlpatterns))`. `daphne` is listed first in `INSTALLED_APPS` so `runserver` runs ASGI with WebSocket support.
- **WSGI (`backend/wsgi.py`):** Standard Django WSGI entry point (HTTP only; does not serve WebSockets).
