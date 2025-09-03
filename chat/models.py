# chat/models.py
import uuid
import uuid
from django.db import models
from django.utils import timezone
from accounts.models import Profile  # Use Profile instead of raw User


class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participants = models.ManyToManyField(Profile, related_name="conversations")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["updated_at"]),
        ]


class Message(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        Profile, on_delete=models.CASCADE, related_name="sent_messages"
    )
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["conversation", "created_at"]),
        ]

    def __str__(self):
        return f"{self.sender_id} → {self.conversation_id}: {self.body[:20]}"


class Room(models.Model):
    ROOM_TYPES = [
        ('video', 'Video Call'),
        ('voice', 'Voice Call'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creator = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="created_rooms")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    room_type = models.CharField(max_length=10, choices=ROOM_TYPES, default='video')
    is_active = models.BooleanField(default=True)
    is_recording = models.BooleanField(default=False)
    max_participants = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['created_at']),
            models.Index(fields=['room_type']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_room_type_display()})"


class RoomParticipant(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="room_participants")
    user = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="room_participations")
    is_moderator = models.BooleanField(default=False)
    is_muted = models.BooleanField(default=False)
    is_video_enabled = models.BooleanField(default=True)
    hand_raised = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('room', 'user')
        ordering = ['-is_moderator', 'joined_at']
        indexes = [
            models.Index(fields=['room', 'left_at']),
            models.Index(fields=['user', 'left_at']),
        ]

    def __str__(self):
        status = "Moderator" if self.is_moderator else "Participant"
        return f"{self.user} - {status} in {self.room}"


class RoomView(models.Model):
    """Tracks when users view rooms"""
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='views')
    user = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='room_views')
    last_viewed = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('room', 'user')
        indexes = [
            models.Index(fields=['room', 'user', '-last_viewed']),
        ]

    def __str__(self):
        return f"{self.user} viewed {self.room} at {self.last_viewed}"


class RoomMessage(models.Model):
    MESSAGE_TYPES = [
        ('text', 'Text Message'),
        ('system', 'System Message'),
        ('reaction', 'Reaction'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="room_messages")
    sender = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="room_messages", null=True, blank=True)
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES, default='text')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['room', 'created_at']),
            models.Index(fields=['sender', 'created_at']),
        ]

    def __str__(self):
        sender = self.sender.user.username if self.sender else 'System'
        return f"{sender} in {self.room}: {self.content[:50]}"
