"""
ASGI config for AWD_ELearning_System project.

It exposes the ASGI callable as a module-level variable named ``application``.

Configured for both HTTP and WebSocket (Django Channels).
"""

import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'AWD_ELearning_System.settings')

django_asgi_app = get_asgi_application()

import Chat.routing  # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": AuthMiddlewareStack(
            URLRouter(Chat.routing.websocket_urlpatterns)
        ),
    }
)
