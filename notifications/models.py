# notifications/models.py
import uuid
from django.db import models
from django.utils import timezone
from accounts.models import Profile
from mediastore.models import Video

class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('like', 'Like'),
        ('comment', 'Comment'),
        ('follow', 'Follow'),
        ('video', 'Video'),
        ('gift', 'Gift'),
        ('milestone', 'Milestone'),
        ('mention', 'Mention'),
        ('new_follower', 'New Follower'),
        ('new_message', 'New Message'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='info')
    data = models.JSONField(default=dict, blank=True)
    
    # Optional fields for different notification types
    sender = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, 
                             related_name='sent_notifications')
    related_video = models.ForeignKey('mediastore.Video', on_delete=models.SET_NULL, 
                                    null=True, blank=True, related_name='notifications')
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        
    def __str__(self):
        return f"{self.get_notification_type_display()} notification for {self.user.username}"
        
    def mark_as_read(self):
        """Mark this notification as read."""
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])
            return True
        return False
