from rest_framework import serializers
from .models import Notification

class NotificationSerializer(serializers.ModelSerializer):
    """
    Serializer for the Notification model
    """
    # Add user-friendly fields
    sender_name = serializers.SerializerMethodField()
    sender_avatar = serializers.SerializerMethodField()
    time_ago = serializers.SerializerMethodField()
    
    class Meta:
        model = Notification
        fields = [
            'id',
            'message',
            'is_read',
            'created_at',
            'notification_type',
            'data',
            'sender',
            'sender_name',
            'sender_avatar',
            'related_video',
            'time_ago'
        ]
        read_only_fields = ['id', 'created_at', 'time_ago']
    
    def get_sender_name(self, obj):
        """Get the display name of the sender if exists"""
        if obj.sender and hasattr(obj.sender, 'profile'):
            return obj.sender.profile.display_name or obj.sender.username
        return None
    
    def get_sender_avatar(self, obj):
        """Get the avatar URL of the sender if exists"""
        if obj.sender and hasattr(obj.sender, 'profile') and obj.sender.profile.avatar:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.sender.profile.avatar.url)
        return None
    
    def get_time_ago(self, obj):
        """Return a human-readable time difference"""
        from django.utils import timezone
        from django.utils.timesince import timesince
        
        now = timezone.now()
        if obj.created_at > now - timezone.timedelta(days=1):
            return f"{timesince(obj.created_at, now)} ago"
        return obj.created_at.strftime('%b %d, %Y')
    
    def to_representation(self, instance):
        """Add related video details if exists"""
        data = super().to_representation(instance)
        
        # Add related video details if exists
        if instance.related_video:
            data['video'] = {
                'id': str(instance.related_video.id),
                'title': instance.related_video.title,
                'thumbnail': instance.related_video.thumbnail_url if hasattr(instance.related_video, 'thumbnail_url') else None
            }
        
        return data
