# Authentication Architecture

> **Purpose:** Document how user identity and session tokens are issued, stored, validated, and revoked across HTTP and WebSockets.

---

## 1. Mechanism

Kanly uses **Django REST Knox** (`knox.auth.TokenAuthentication`) configured as the sole default authentication class in `REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]` (`backend/settings.py`).

- **User Model:** `accounts.CustomUser` with `USERNAME_FIELD = "email"`.
- **Token Settings:** No custom `REST_KNOX` dict is defined in `settings.py`; Knox defaults apply (10-hour token TTL, hashed token storage in `knox.AuthToken`).

---

## 2. HTTP Flow

1. **Register (`POST /api/accounts/register/`):** `RegisterApi` (`AllowAny`) creates `CustomUser` via `CustomUserManager.create_user()`. Does **not** return a token; frontend `RegisterPage.tsx` immediately calls `POST /api/accounts/login/`.
2. **Login (`POST /api/accounts/login/`):** `LoginApi` (`AllowAny`) validates credentials via `django.contrib.auth.authenticate(email=email, password=password)`, creates `AuthToken.objects.create(user)[1]`, and returns `{success, message, token, user}`.
3. **Client Storage (`src/lib/auth.ts`):** Stores `auth_token` and `auth_user` in `localStorage` (if "Remember me" is checked) or `sessionStorage`.
4. **Authenticated Requests:** Axios request interceptor (`src/api/client.ts`) attaches `Authorization: Token <token>`.
5. **Logout (`POST /api/accounts/logout/`):** `LogoutApi` (`IsAuthenticated`) calls `req.auth.delete()`, invalidating that token.

---

## 3. WebSocket Flow (`boards/ws_auth.py`)

`KnoxTokenAuthMiddleware` wraps `URLRouter(websocket_urlpatterns)` in `backend/asgi.py`:
1. Extracts token from query string `?token=<key>` (used by `useBoardRealtime.ts`), or falls back to `Authorization: Token <key>` header.
2. Calls `TokenAuthentication().authenticate_credentials(token_key.encode("utf-8"))` via `database_sync_to_async`.
3. Sets `scope["user"]` to the authenticated user or `AnonymousUser()`.
4. `BoardConsumer.connect()` closes with code `4001` if unauthenticated.

**Security Note:** Passing the Knox token in `?token=` exposes it in server/proxy access logs.
