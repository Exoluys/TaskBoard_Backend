from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth.models import AnonymousUser
from knox.auth import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


@database_sync_to_async
def _authenticate_knox_token(token_key: str):
    if not token_key:
        return AnonymousUser()
    try:
        user, _auth = TokenAuthentication().authenticate_credentials(token_key.encode("utf-8"))
        return user
    except AuthenticationFailed:
        return AnonymousUser()


class KnoxTokenAuthMiddleware(BaseMiddleware):
    """Authenticate WebSocket connections using Knox Token via ?token= or Authorization header."""

    async def __call__(self, scope, receive, send):
        token = None
        query_string = scope.get("query_string", b"").decode("utf-8")
        if query_string:
            params = parse_qs(query_string)
            if "token" in params and params["token"]:
                token = params["token"][0]

        if not token:
            headers = dict(scope.get("headers", []))
            auth_header = headers.get(b"authorization", b"").decode("utf-8")
            if auth_header.startswith("Token "):
                token = auth_header.split(" ", 1)[1].strip()

        scope["user"] = await _authenticate_knox_token(token or "")
        return await super().__call__(scope, receive, send)
