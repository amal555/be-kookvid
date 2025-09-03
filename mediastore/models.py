from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator
from django.db.models.signals import post_save
from django.dispatch import receiver
from accounts import models as accounts_models 
import uuid
import os
import subprocess

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

class Video(models.Model):
    CATEGORY_CHOICES = [
        ('reels', 'Reels'),
        ('travel', 'Travel'),
        ('technology', 'Technology'),
        ('fitness', 'Fitness'),
        ('gaming', 'Gaming'),
        ('lifestyle', 'Lifestyle'),
        ('music', 'Music'),
        ('food', 'Food'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    creator = models.ForeignKey(accounts_models.Profile, on_delete=models.CASCADE, related_name='videos')

    video_file = models.FileField(
        upload_to='videos/',
        validators=[FileExtensionValidator(allowed_extensions=['mp4', 'webm', 'mov'])]
    )
    thumbnail = models.ImageField(upload_to='thumbnails/', blank=True, null=True)

    video_format = models.CharField(max_length=20, blank=True)
    aspect_ratio = models.CharField(max_length=20, blank=True)
    upload_timestamp = models.DateTimeField(blank=True, null=True)

    duration = models.DurationField(blank=True, null=True)
    views = models.PositiveIntegerField(default=0)
    likes_count = models.PositiveIntegerField(default=0)
    comments_count = models.PositiveIntegerField(default=0)
    shares_count = models.PositiveIntegerField(default=0)
    is_reel = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)

    tags = models.ManyToManyField(Tag, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_reel = models.BooleanField(default=False)

    def __str__(self):
        return self.title

    def generate_thumbnail(self):
        """Generates a thumbnail from the video using ffmpeg."""
        if not self.video_file:
            return

        # Temporary local file path for thumbnail
        from django.conf import settings
        base_path = settings.MEDIA_ROOT if hasattr(settings, 'MEDIA_ROOT') else '/tmp'
        thumbnail_filename = f"{uuid.uuid4()}.jpg"
        thumbnail_path = os.path.join(base_path, 'thumbnails', thumbnail_filename)

        # Ensure thumbnails dir exists
        os.makedirs(os.path.dirname(thumbnail_path), exist_ok=True)

        # Run ffmpeg to capture a frame at 1 second
        video_path = self.video_file.path
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-ss', '00:00:01.000',
            '-vframes', '1',
            thumbnail_path
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # Save thumbnail to model field
        from django.core.files import File
        with open(thumbnail_path, 'rb') as f:
            self.thumbnail.save(thumbnail_filename, File(f), save=False)

    def record_view(self, user_profile):
        """
        Record a view from a user if they haven't viewed this video before.
        Each user can only be counted once per video.
        
        Args:
            user_profile: The Profile instance of the user viewing the video
            
        Returns:
            bool: True if a new view was recorded, False if it was a repeat view
        """
        from django.db.models import F
        
        # Check if user has ever viewed this video before
        has_viewed = self.interactions.filter(
            user=user_profile,
            interaction_type='view'
        ).exists()
        
        if not has_viewed:
            # Create the interaction
            VideoInteraction.objects.create(
                user=user_profile,
                video=self,
                interaction_type='view'
            )
            
            # Update the view count atomically
            Video.objects.filter(id=self.id).update(
                views_count=F('views_count') + 1,
                views=F('views') + 1  # Update both fields for backward compatibility
            )
            
            # Refresh the instance to get the updated view count
            self.refresh_from_db()
            return True
            
        return False


class Like(models.Model):
    user = models.ForeignKey(accounts_models.Profile, on_delete=models.CASCADE)
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'video']


class Comment(models.Model):
    user = models.ForeignKey(
        accounts_models.Profile, 
        on_delete=models.CASCADE, 
        related_name="comments"
    )
    video = models.ForeignKey(
        "Video", 
        on_delete=models.CASCADE, 
        related_name="comments"
    )
    parent = models.ForeignKey(
        "self", 
        null=True, 
        blank=True, 
        related_name="replies", 
        on_delete=models.CASCADE
    )
    likes_count = models.PositiveIntegerField(default=0)
    mentions = models.ManyToManyField(accounts_models.Profile, blank=True, related_name="mentioned_in_comments")
    # likes_count = models.PositiveIntegerField(default=0)
    timestamp = models.DateTimeField(blank=True, null=True)
    content = models.TextField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_reply(self):
        return self.parent is not None

    def __str__(self):
        return f"Comment by {self.user} on {self.video}"


class CommentLike(models.Model):
    user = models.ForeignKey(
        accounts_models.Profile, 
        on_delete=models.CASCADE, 
        related_name="comment_likes"
    )
    comment = models.ForeignKey(
        Comment, 
        on_delete=models.CASCADE, 
        related_name="likes"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["user", "comment"]

    def __str__(self):
        return f"{self.user} liked comment {self.comment.id}"

class Follow(models.Model):
    follower = models.ForeignKey(accounts_models.Profile, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(accounts_models.Profile, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['follower', 'following']



from django.db import models
from django.contrib.postgres.fields import JSONField

class VideoInteraction(models.Model):
    INTERACTION_TYPES = [
        ('view', 'View'),
        ('like', 'Like'),
        ('share', 'Share'),
        ('comment', 'Comment'),
        ('complete', 'Complete'),
    ]
    
    user = models.ForeignKey('accounts.Profile', on_delete=models.CASCADE, related_name='video_interactions')
    video = models.ForeignKey('Video', on_delete=models.CASCADE, related_name='interactions')
    interaction_type = models.CharField(max_length=20, choices=INTERACTION_TYPES)
    metadata = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'video', 'interaction_type']),
            models.Index(fields=['timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user} - {self.get_interaction_type_display()} - {self.video}"



@receiver(post_save, sender=VideoInteraction)
def update_video_metrics(sender, instance, created, **kwargs):
    """
    Update video metrics (views, likes, etc.) when an interaction is created.
    """
    if not created:
        return

    video = instance.video
    if instance.interaction_type == 'view':
        # Update the view count
        video.views_count = video.interactions.filter(interaction_type='view').count()
        video.save(update_fields=['views_count'])