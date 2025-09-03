import os
import django
from django.core.asgi import get_asgi_application

# Set the default Django settings module before importing other Django modules
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kookvid.settings')
django.setup()  # This must be called before importing models or any Django code

# Now it's safe to import other modules
from channels.routing import ProtocolTypeRouter, URLRouter
from django.urls import path
import chat.consumers as consumers
import notifications.consumers as notification_consumers
from chat.middleware import JWTAuthMiddleware

# WebSocket URL patterns
websocket_urlpatterns = [
    path("ws/chat/<uuid:conversation_id>/", consumers.ChatConsumer.as_asgi()),
    path("ws/chat/<str:conversation_id>/", consumers.ChatConsumer.as_asgi()),
    path("ws/room/<uuid:room_id>/", consumers.RoomConsumer.as_asgi()),
    path("ws/room/<str:room_id>/", consumers.RoomConsumer.as_asgi()),
    path("ws/notifications/", notification_consumers.NotificationConsumer.as_asgi()),
]

# ASGI application
application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": JWTAuthMiddleware(
        URLRouter(websocket_urlpatterns)
    ),
})