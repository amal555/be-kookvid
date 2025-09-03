from django.db.models import Q, Count, F
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ViewSet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import Conversation, Message, Room, RoomParticipant, RoomMessage
from .serializers import (
    ConversationSerializer, MessageSerializer, 
    RoomSerializer, RoomMessageSerializer, RoomParticipantSerializer
)
from accounts.models import Profile, User
from .pagination import MessagePagination

class RoomViewSet(viewsets.ModelViewSet):
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'id'
    lookup_url_kwarg = 'roomId'

    def get_queryset(self):
        return Room.objects.filter(
            Q(participants__user=self.request.user.profile) |
            Q(creator=self.request.user.profile)
        ).distinct().order_by('-updated_at')

    def perform_create(self, serializer):
        room = serializer.save(creator=self.request.user.profile)
        RoomParticipant.objects.create(
            room=room,
            user=self.request.user.profile,
            is_moderator=True
        )

    @action(detail=True, methods=['post'])
    def join(self, request, roomId=None):
        room = self.get_object()
        participant, created = RoomParticipant.objects.get_or_create(
            room=room,
            user=request.user.profile,
            defaults={'joined_at': timezone.now()}
        )
        
        if not created and participant.left_at:
            participant.left_at = None
            participant.save(update_fields=['left_at'])
            
        return Response(RoomSerializer(room, context={'request': request}).data)

    @action(detail=True, methods=['post'])
    def leave(self, request, roomId=None):
        room = self.get_object()
        RoomParticipant.objects.filter(
            room=room,
            user=request.user.profile
        ).update(left_at=timezone.now())
        
        return Response({'status': 'left room'})

    @action(detail=True, methods=['put'])
    def toggle_mute(self, request, roomId=None):
        room = self.get_object()
        participant = get_object_or_404(
            RoomParticipant,
            room=room,
            user=request.user.profile,
            left_at__isnull=True
        )
        participant.is_muted = not participant.is_muted
        participant.save(update_fields=['is_muted'])
        return Response({'is_muted': participant.is_muted})

    @action(detail=True, methods=['put'])
    def toggle_video(self, request, roomId=None):
        room = self.get_object()
        participant = get_object_or_404(
            RoomParticipant,
            room=room,
            user=request.user.profile,
            left_at__isnull=True
        )
        participant.is_video_enabled = not participant.is_video_enabled
        participant.save(update_fields=['is_video_enabled'])
        return Response({'is_video_enabled': participant.is_video_enabled})

    @action(detail=True, methods=['put'])
    def toggle_hand_raise(self, request, roomId=None):
        room = self.get_object()
        participant = get_object_or_404(
            RoomParticipant,
            room=room,
            user=request.user.profile,
            left_at__isnull=True
        )
        participant.hand_raised = not participant.hand_raised
        participant.save(update_fields=['hand_raised'])
        return Response({'hand_raised': participant.hand_raised})

    @action(detail=True, methods=['put'])
    def toggle_recording(self, request, roomId=None):
        room = self.get_object()
        if room.creator != request.user.profile:
            return Response(
                {'detail': 'Only room creator can toggle recording'},
                status=status.HTTP_403_FORBIDDEN
            )
        room.is_recording = not room.is_recording
        room.save(update_fields=['is_recording'])
        return Response({'is_recording': room.is_recording})

    @action(detail=True, methods=['get'])
    def participants(self, request, roomId=None):
        room = self.get_object()
        participants = RoomParticipant.objects.filter(
            room=room,
            left_at__isnull=True
        ).select_related('user__user')
        serializer = RoomParticipantSerializer(participants, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def invite(self, request, roomId=None):
        room = self.get_object()
        emails = request.data.get('emails', [])
        if not isinstance(emails, list):
            return Response(
                {'detail': 'emails must be a list'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get or create user profiles for emails
        profiles = []
        for email in emails:
            try:
                user = User.objects.get(email=email)
                profiles.append(user.profile)
            except User.DoesNotExist:
                # Handle sending email invitation
                pass

        # Add users to room
        for profile in profiles:
            RoomParticipant.objects.get_or_create(
                room=room,
                user=profile
            )

        return Response(
            {'detail': f'Invited {len(profiles)} users to the room'},
            status=status.HTTP_200_OK
        )

class RoomMessageViewSet(viewsets.ModelViewSet):
    serializer_class = RoomMessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = MessagePagination

    def get_queryset(self):
        return RoomMessage.objects.filter(
            room_id=self.kwargs['roomId'],
            room__participants__user=self.request.user.profile
        ).order_by('created_at')

    def perform_create(self, serializer):
        room = get_object_or_404(Room, id=self.kwargs['roomId'])
        serializer.save(
            room=room,
            sender=self.request.user.profile
        )

    @action(detail=False, methods=['post'])
    def reaction(self, request, roomId=None):
        room = get_object_or_404(Room, id=roomId)
        message = get_object_or_404(RoomMessage, id=request.data.get('message_id'))
        
        # In a real implementation, you'd store reactions in a separate model
        # For now, we'll just return a success response
        return Response({
            'status': 'reaction received',
            'message_id': message.id,
            'reaction': request.data.get('reaction')
        })

class RoomParticipantViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RoomParticipantSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return RoomParticipant.objects.filter(
            room_id=self.kwargs['roomId'],
            left_at__isnull=True
        ).select_related('user__user')

    @action(detail=True, methods=['post'])
    def toggle_moderator(self, request, roomId=None, pk=None):
        if not request.user.profile == Room.objects.get(id=roomId).creator:
            return Response(
                {'detail': 'Only room creator can change moderator status'},
                status=status.HTTP_403_FORBIDDEN
            )
            
        participant = self.get_object()
        participant.is_moderator = not participant.is_moderator
        participant.save(update_fields=['is_moderator'])
        return Response({'is_moderator': participant.is_moderator})

class ConversationsListCreateAPI(generics.ListAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        profile = self.request.user.profile
        return Conversation.objects.filter(participants=profile).order_by("-created_at")



from django.db.models import Count

@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def conversation_by_phone(request):
    phone = request.data.get("phone")
    if not phone:
        return Response({"detail": "Phone number is required"}, status=status.HTTP_400_BAD_REQUEST)

    # Check if the user is trying to message themselves
    me = request.user.profile
    if str(me.phone) == str(phone):  # Convert both to string to ensure comparison works
        return Response(
            {"detail": "You cannot start a conversation with yourself"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        other = Profile.objects.get(phone=phone)
    except Profile.DoesNotExist:
        return Response(
            {"detail": "User with this phone number not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    # Check if a conversation already exists between these two users
    existing_convos = Conversation.objects.annotate(
        num_participants=Count('participants')
    ).filter(
        participants=me
    ).filter(
        participants=other
    ).filter(
        num_participants=2  # Ensures only these two participants
    )
    
    if existing_convos.exists():
        # Use the existing conversation
        convo = existing_convos.first()
    else:
        # Create a new conversation
        convo = Conversation.objects.create()
        convo.participants.add(me, other)

    serializer = ConversationSerializer(convo, context={"request": request})
    return Response(serializer.data, status=status.HTTP_200_OK)
class MessagesListAPI(generics.ListAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        convo_id = self.kwargs.get("conversation_id")
        profile = self.request.user.profile
        return Message.objects.filter(
            conversation_id=convo_id,
            conversation__participants=profile,
        )


class MarkReadAPI(generics.UpdateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Message.objects.all()
    http_method_names = ['post', 'put', 'patch']  # Add 'post' to allowed methods

    def post(self, request, *args, **kwargs):
        return self.update(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        convo_id = kwargs.get("conversation_id")
        profile = request.user.profile

        updated = Message.objects.filter(
            conversation_id=convo_id,
            conversation__participants=profile,
            is_read=False,
        ).exclude(sender=profile).update(is_read=True)

        return Response({
            "ok": True,
            "updated_count": updated
        })



from rest_framework import generics, permissions
from rest_framework.pagination import PageNumberPagination
from .models import Conversation
from .serializers import ConversationListSerializer
from .pagination import ConversationPagination


class ConversationsListAPI(generics.ListAPIView):
    serializer_class = ConversationListSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = ConversationPagination

    def get_queryset(self):
        profile = self.request.user.profile
        return Conversation.objects.filter(participants=profile).order_by("-updated_at")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context



@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def my_conversations(request):
    """
    List all conversations for the logged-in user with pagination.
    Query params: ?page=1&limit=20
    """
    me = getattr(request.user, "profile", None)
    if not me:
        return Response({"detail": "profile missing"}, status=status.HTTP_400_BAD_REQUEST)

    # fetch all conversations for user
    convos = Conversation.objects.filter(participants=me).order_by("-updated_at")

    # pagination params
    page = int(request.query_params.get("page", 1))
    limit = int(request.query_params.get("limit", 20))

    paginator = Paginator(convos, limit)
    current_page = paginator.get_page(page)

    serializer = ConversationSerializer(current_page, many=True, context={"request": request})

    return Response({
        "conversations": serializer.data,
        "total": paginator.count,
        "page": page,
        "limit": limit
    }, status=status.HTTP_200_OK)

from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404

from .models import Conversation, Message
from .serializers import MessageSerializer


class MessagePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "limit"
    max_page_size = 100
    
    def get_paginated_response(self, data):
        return Response({
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'count': self.page.paginator.count,
            'results': data,
            'page_size': self.get_page_size(self.request)
        })


# class MessageListCreateView(generics.ListCreateAPIView):
#     serializer_class = MessageSerializer
#     permission_classes = [permissions.IsAuthenticated]
#     pagination_class = MessagePagination

#     def get_queryset(self):
#         conversation_id = self.kwargs["conversation_id"]  # <- use id not uuid
#         conversation = get_object_or_404(Conversation, id=conversation_id)
#         return conversation.messages.order_by("created_at")

#     def create(self, request, *args, **kwargs):
#         conversation_id = kwargs["conversation_id"]  # <- use id not uuid
#         conversation = get_object_or_404(Conversation, id=conversation_id)
#         message = Message.objects.create(
#             conversation=conversation,
#             sender=request.user.profile,
#             body=request.data.get("body", "").strip()
#         )
#         serializer = self.get_serializer(message)
#         return Response(serializer.data)


from notifications.models import Notification  # <-- import your Notification model

class MessageListCreateView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = MessagePagination

    def get_queryset(self):
        conversation_id = self.kwargs["conversation_id"]
        conversation = get_object_or_404(Conversation, id=conversation_id)
        # Return messages in descending order (newest first) and apply pagination
        return conversation.messages.all().order_by("-created_at")

    def create(self, request, *args, **kwargs):
        conversation_id = kwargs["conversation_id"]
        conversation = get_object_or_404(Conversation, id=conversation_id)

        # create message
        message = Message.objects.create(
            conversation=conversation,
            sender=request.user.profile,
            body=request.data.get("body", "").strip()
        )

        # 🔔 Create notifications for all other participants in the conversation
        other_participants = conversation.participants.exclude(id=request.user.profile.id)
        for participant in other_participants:
            Notification.objects.create(
                recipient=participant,  # ✅ must be a Profile
                sender=request.user.profile,  # ✅ sender is Profile
                type="message",  # you can add this in NOTIFICATION_TYPES if not already
                title="New Message",
                message=f"New message from {request.user.phone}",
                related_user=request.user.profile,  # optional
            )

        serializer = self.get_serializer(message)
        return Response(serializer.data, status=status.HTTP_201_CREATED)



from rest_framework.permissions import AllowAny

@api_view(['GET'])
@permission_classes([AllowAny]) 
def debug_online_users(request):
    from chat.presence import presence
    online_users = []
    for user_id in presence.get_online_users():
        try:
            profile = Profile.objects.get(user_id=user_id)
            online_users.append({
                'user_id': user_id,
                'phone': getattr(profile, 'phone', 'N/A'),
                'channels': list(presence.get_user_channels(user_id))
            })
        except Profile.DoesNotExist:
            continue
            
    return Response({
        'online_users': online_users,
        'total_online': len(online_users)
    })