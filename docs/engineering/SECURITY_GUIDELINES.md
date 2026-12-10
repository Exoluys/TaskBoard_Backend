# Security Guidelines

> **Purpose:** Security invariants and hardening rules for Kanly.

---

1. **Object-Level Authorization:** Never rely solely on `get_queryset()` when an endpoint accepts a foreign key to another resource (e.g., `Task.column`, `Column.board`). Always verify `can_edit_board(request.user, target_board)` on **both** source and destination objects.
2. **Serializer Field Allowlists:** Prefer explicit `fields` and `read_only_fields` over `fields = "__all__"`.
3. **Authentication:** All non-public endpoints must require `IsAuthenticated`; WebSocket consumers must reject unauthenticated (`4001`) and unauthorized (`4003`) connections in `connect()`.
4. **Token Hygiene:** Do not log WebSocket query strings containing `?token=...`. (Recommended: migrate to short-lived WS tickets or subprotocol/cookie auth.)
5. **Production Settings:** Never deploy with `DEBUG=True`, the default fallback `SECRET_KEY`, or wildcard `ALLOWED_HOSTS`.
