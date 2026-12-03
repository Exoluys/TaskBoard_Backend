import os

from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")

django_asgi_app = get_asgi_application()

from boards.routing import websocket_urlpatterns  # noqa: E402
from boards.ws_auth import KnoxTokenAuthMiddleware  # noqa: E402

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": KnoxTokenAuthMiddleware(URLRouter(websocket_urlpatterns)),
})
