from django.urls import re_path
from . import consumers

# WebSocket URL patterns
websocket_urlpatterns = [
    # Chat WebSocket
    re_path(r'ws/chat/(?P<conversation_id>[^/]+)/$', consumers.ChatConsumer.as_asgi()),
    
    # Room WebSocket - for video/voice chat rooms
    re_path(r'ws/room/(?P<room_id>[\w-]+)/$', consumers.RoomConsumer.as_asgi()),
]
