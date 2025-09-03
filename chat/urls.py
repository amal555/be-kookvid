from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views

# Create a router for the room viewsets
router = DefaultRouter()
router.register(r'rooms', views.RoomViewSet, basename='room')

# Nested routers for room-related endpoints
room_messages_router = DefaultRouter()
room_messages_router.register(r'messages', views.RoomMessageViewSet, basename='room-message')

room_participants_router = DefaultRouter()
room_participants_router.register(r'participants', views.RoomParticipantViewSet, basename='room-participant')

urlpatterns = [
    # Include the router URLs
    path('', include(router.urls)),
    
    # Nested room routes
    path('rooms/<uuid:room_id>/', include([
        # Room actions
        path('join/', views.RoomViewSet.as_view({'post': 'join'}), name='room-join'),
        path('leave/', views.RoomViewSet.as_view({'post': 'leave'}), name='room-leave'),
        path('mute/', views.RoomViewSet.as_view({'put': 'toggle_mute'}), name='room-mute'),
        path('video/', views.RoomViewSet.as_view({'put': 'toggle_video'}), name='room-video'),
        path('hand-raise/', views.RoomViewSet.as_view({'put': 'toggle_hand_raise'}), name='room-hand-raise'),
        path('recording/', views.RoomViewSet.as_view({'put': 'toggle_recording'}), name='room-recording'),
        path('invite/', views.RoomViewSet.as_view({'post': 'invite'}), name='room-invite'),
        
        # Nested routes for messages and participants
        path('', include(room_messages_router.urls)),
        path('', include(room_participants_router.urls)),
    ])),
    
    # Existing chat endpoints
    path("conversation/by-phone/", views.conversation_by_phone, name="conversation-by-phone"),
    path("my_conversations/", views.my_conversations, name="my_conversations"),
    path("conversations/<uuid:conversation_id>/messages/", views.MessageListCreateView.as_view(), name="messages"),
    path('conversations/', views.ConversationsListAPI.as_view(), name='conversation-list'),
    path("conversations/<uuid:conversation_id>/read/", views.MarkReadAPI.as_view(), name="mark-read"),
    path('debug/online-users/', views.debug_online_users, name='debug_online_users'),
]