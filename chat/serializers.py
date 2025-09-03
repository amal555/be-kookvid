from rest_framework import serializers
from accounts.models import Profile
from .models import Conversation, Message,RoomParticipant,RoomMessage,Room
from .presence import presence
from django.conf import settings


class ProfileLiteSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    name = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        fields = ["id", "name", "avatar", "email"]

    def get_name(self, obj):
        # Prefer username, then phone, then display_name -> full name -> email username
        user = obj.user
        uname = (getattr(user, 'username', '') or '').strip()
        if uname:
            return uname
        ph = (obj.phone or '').strip()
        if ph:
            return ph
        name = (obj.display_name or '').strip()
        if name:
            return name
        fullname = f"{user.first_name} {user.last_name}".strip()
        if fullname:
            return fullname
        email = getattr(user, 'email', '') or ''
        return email.split('@')[0] if email else 'Unknown'

    def get_avatar(self, obj):
        from django.conf import settings
        request = self.context.get('request')
        if obj.avatar:
            url = obj.avatar.url
            return request.build_absolute_uri(url) if request else url
        # Fallback default avatar
        default_rel = getattr(settings, 'DEFAULT_AVATAR_PATH', f"{settings.MEDIA_URL.rstrip('/')}/avatars/default.png")
        return request.build_absolute_uri(default_rel) if request else default_rel


class MessageSerializer(serializers.ModelSerializer):
    sender = serializers.SerializerMethodField()
    is_sent = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ["id", "body", "sender", "created_at", "is_read", "is_sent"]

    def get_sender(self, obj):
        user = obj.sender.user
        request = self.context.get('request')
        avatar_url = None
        if obj.sender.avatar:
            url = obj.sender.avatar.url
            avatar_url = request.build_absolute_uri(url) if request else url

        # Build a robust display name
        uname = (getattr(user, 'username', '') or '').strip()
        if uname:
            display_name = uname
        else:
            phone = (getattr(obj.sender, 'phone', '') or '').strip()
            if phone:
                display_name = phone
            else:
                dn = (getattr(obj.sender, 'display_name', '') or '').strip()
                if dn:
                    display_name = dn
                else:
                    full = f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip()
                    if full:
                        display_name = full
                    else:
                        email = getattr(user, 'email', None) or ''
                        display_name = email.split('@')[0] if email else 'Unknown'

        return {
            "id": obj.sender.id,
            "name": display_name,
            "email": getattr(user, 'email', None),
            "avatar": avatar_url
        }
        
    def get_is_sent(self, obj):
        request = self.context.get('request')
        if request and hasattr(request, 'user') and hasattr(request.user, 'profile'):
            return obj.sender == request.user.profile
        return False


class ConversationSerializer(serializers.ModelSerializer):
    participants = ProfileLiteSerializer(many=True, read_only=True)
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ["id", "participants", "created_at", "last_message"]

    def get_last_message(self, obj):
        m = obj.messages.order_by("-created_at").first()
        return MessageSerializer(m, context=self.context).data if m else None



from rest_framework import serializers
from .models import Conversation, Message

class ConversationListSerializer(serializers.ModelSerializer):
    conversationUuid = serializers.UUIDField(source="id", read_only=True)
    lastMessage = serializers.SerializerMethodField()
    lastMessageTime = serializers.SerializerMethodField()
    unreadCount = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    mobile = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    isOnline = serializers.SerializerMethodField()
    id = serializers.SerializerMethodField()
    onlineUsers = serializers.SerializerMethodField()  

    class Meta:
        model = Conversation
        fields = [
            "conversationUuid", "id", "name", "username", "mobile", "avatar",
            "lastMessage", "lastMessageTime", "unreadCount", "isOnline",
            "onlineUsers"
        ]

    def get_lastMessage(self, obj):
        msg = obj.messages.order_by("-created_at").first()
        return msg.body if msg else None

    def get_lastMessageTime(self, obj):
        msg = obj.messages.order_by("-created_at").first()
        return msg.created_at.isoformat() if msg else None

    def get_unreadCount(self, obj):
        profile = self.context['request'].user.profile
        return obj.messages.filter(is_read=False).exclude(sender=profile).count()

    def get_name(self, obj):
        profile = self.context['request'].user.profile
        other = obj.participants.exclude(id=profile.id).first()
        if not other:
            return "Unknown"
        # Prefer username, then phone, then display_name -> full name -> email username
        user = other.user
        if getattr(user, 'username', None):
            uname = (user.username or '').strip()
            if uname:
                return uname
        if other.phone:
            ph = other.phone.strip()
            if ph:
                return ph
        name = (other.display_name or '').strip()
        if not name:
            name = f"{user.first_name} {user.last_name}".strip()
        if not name:
            email = getattr(user, 'email', '') or ''
            name = email.split('@')[0] if email else 'Unknown'
        return name

    def get_username(self, obj):
        profile = self.context['request'].user.profile
        other = obj.participants.exclude(id=profile.id).first()
        if not other:
            return None
        uname = (getattr(other.user, 'username', '') or '').strip()
        return uname or None

    def get_mobile(self, obj):
        profile = self.context['request'].user.profile
        other = obj.participants.exclude(id=profile.id).first()
        return other.phone if other else None

    def get_avatar(self, obj):
        profile = self.context['request'].user.profile
        other = obj.participants.exclude(id=profile.id).first()
        request = self.context.get('request')
        if other and other.avatar:
            url = other.avatar.url
            return request.build_absolute_uri(url) if request else url
        # Fallback to default avatar path
        default_rel = getattr(settings, 'DEFAULT_AVATAR_PATH', f"{settings.MEDIA_URL.rstrip('/')}/avatars/default.png")
        return request.build_absolute_uri(default_rel) if request else default_rel

    def get_isOnline(self, obj):
        profile = self.context['request'].user.profile
        other = obj.participants.exclude(id=profile.id).first()
        
        # Debug logging
        if other:
            is_online = presence.is_online(str(other.user.id))
            print(f"User {other.user.id} (phone: {other.phone}) online status: {is_online}")
            return is_online
        return False
        
    def get_onlineUsers(self, obj):
        """Return list of online user IDs in this conversation"""
        online_users = []
        profile = self.context['request'].user.profile
        
        # Get all participants except the current user
        participants = obj.participants.exclude(id=profile.id)
        
        for participant in participants:
            user_id = str(participant.user.id)
            is_online = presence.is_online(user_id)
            print(f"Checking participant {participant.id} (user_id: {user_id}): {is_online}")
            if is_online:
                online_users.append(user_id)
                
        return online_users
    
    def get_id(self, obj):
        """Return the other participant's user id (Profile.id)."""
        profile = self.context['request'].user.profile
        other = obj.participants.exclude(id=profile.id).first()
        return other.id if other else None


class RoomParticipantSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.user.username', read_only=True)
    avatar = serializers.SerializerMethodField()
    is_online = serializers.SerializerMethodField()

    class Meta:
        model = RoomParticipant
        fields = [
            'id', 'user_id', 'username', 'is_moderator', 'is_muted', 
            'is_video_enabled', 'hand_raised', 'joined_at', 'left_at',
            'avatar', 'is_online'
        ]
        read_only_fields = fields

    def get_avatar(self, obj):
        request = self.context.get('request')
        if obj.user.avatar:
            url = obj.user.avatar.url
            return request.build_absolute_uri(url) if request else url
        return None

    def get_is_online(self, obj):
        from .presence import presence
        return presence.is_online(str(obj.user.user.id))


class RoomMessageSerializer(serializers.ModelSerializer):
    sender_id = serializers.UUIDField(source='sender.id', read_only=True, allow_null=True)
    sender_name = serializers.SerializerMethodField()
    sender_avatar = serializers.SerializerMethodField()
    is_me = serializers.SerializerMethodField()

    class Meta:
        model = RoomMessage
        fields = [
            'id', 'room_id', 'sender_id', 'sender_name', 'sender_avatar',
            'message_type', 'content', 'created_at', 'is_me'
        ]
        read_only_fields = fields

    def get_sender_name(self, obj):
        if obj.sender:
            return obj.sender.user.username
        return 'System'

    def get_sender_avatar(self, obj):
        if not obj.sender or not obj.sender.avatar:
            return None
        request = self.context.get('request')
        url = obj.sender.avatar.url
        return request.build_absolute_uri(url) if request else url

    def get_is_me(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.sender and obj.sender.user == request.user


class RoomSerializer(serializers.ModelSerializer):
    creator_id = serializers.UUIDField(source='creator.id', read_only=True)
    creator_name = serializers.CharField(source='creator.user.username', read_only=True)
    participant_count = serializers.SerializerMethodField()
    is_moderator = serializers.SerializerMethodField()
    participants = RoomParticipantSerializer(
        source='room_participants', 
        many=True, 
        read_only=True
    )
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = [
            'id', 'title', 'description', 'room_type', 'is_active', 'is_recording',
            'max_participants', 'created_at', 'updated_at', 'creator_id', 
            'creator_name', 'participant_count', 'is_moderator', 'participants',
            'last_message', 'unread_count'
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'creator_id', 'creator_name',
            'participant_count', 'is_moderator', 'participants', 'last_message',
            'unread_count'
        ]

    def get_participant_count(self, obj):
        return obj.room_participants.filter(left_at__isnull=True).count()

    def get_is_moderator(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.room_participants.filter(
            user__user=request.user,
            is_moderator=True,
            left_at__isnull=True
        ).exists()

    def get_last_message(self, obj):
        last_message = obj.room_messages.order_by('-created_at').first()
        if last_message:
            return RoomMessageSerializer(last_message, context=self.context).data
        return None

    def get_unread_count(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return 0
        
        # Get the last time the user viewed the room
        last_view = obj.room_views.filter(
            user__user=request.user
        ).order_by('-last_viewed').first()
        
        if last_view:
            return obj.room_messages.filter(
                created_at__gt=last_view.last_viewed
            ).exclude(sender__user=request.user).count()
        
        # If never viewed, count all messages except user's own
        return obj.room_messages.exclude(sender__user=request.user).count()