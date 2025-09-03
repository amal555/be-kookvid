from rest_framework import serializers
from django.utils.dateparse import parse_datetime
from .models import Video, Tag ,Like
from moviepy.editor import VideoFileClip
from datetime import timedelta


class VideoUploadSerializer(serializers.ModelSerializer):
    tags = serializers.CharField(required=False, allow_blank=True)
    # is_reel = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = [
            'title', 'description', 'category', 'tags',
            'video_file', 'video_format', 'aspect_ratio',
            'upload_timestamp', 'duration', 'thumbnail', 'is_reel'
        ]

    def to_internal_value(self, data):
        # Normalize category before validation
        if 'category' in data and isinstance(data['category'], str):
            data['category'] = data['category'].strip().lower()
        return super().to_internal_value(data)

    def create(self, validated_data):
        tags_string = validated_data.pop('tags', '')
        tag_list = [t.strip() for t in tags_string.split(',') if t.strip()]

        ts = validated_data.get('upload_timestamp')
        if isinstance(ts, str):
            validated_data['upload_timestamp'] = parse_datetime(ts)

        # Calculate is_reel before saving
        aspect_ratio = validated_data.get('aspect_ratio')
        validated_data['is_reel'] = self._calculate_is_reel(aspect_ratio)

        # Save video
        video = Video.objects.create(**validated_data)

        # Extract duration
        try:
            clip = VideoFileClip(video.video_file.path)
            video.duration = timedelta(seconds=int(clip.duration))
            clip.close()
            video.save(update_fields=['duration'])
        except Exception as e:
            print(f"Error extracting duration: {e}")

        # Save tags
        for tag_name in tag_list:
            tag_obj, _ = Tag.objects.get_or_create(name=tag_name)
            video.tags.add(tag_obj)

        # Generate and save thumbnail
        video.generate_thumbnail()
        video.save(update_fields=['thumbnail', 'is_reel'])

        return video

    def _calculate_is_reel(self, aspect_ratio):
        if not aspect_ratio:
            return False
        try:
            width, height = map(float, aspect_ratio.split(':'))
            ratio = width / height
            return 0.55 <= ratio <= 0.6
        except (ValueError, ZeroDivisionError):
            return False

#get all videos with detailed information
from django.utils.timesince import timesince
from django.utils import timezone
from .models import Like

class VideoDetailSerializer(serializers.ModelSerializer):
    thumbnail = serializers.SerializerMethodField()
    videoUrl = serializers.SerializerMethodField()
    duration = serializers.SerializerMethodField()
    views = serializers.SerializerMethodField()
    likes = serializers.SerializerMethodField()
    uploadedAt = serializers.SerializerMethodField()
    creator = serializers.SerializerMethodField()
    tags = serializers.SerializerMethodField()
    isReel = serializers.BooleanField(source='is_reel')
    comments = serializers.SerializerMethodField()
    isLiked = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = [
            'id', 'title', 'description', 'thumbnail', 'videoUrl',
            'duration', 'views', 'likes', 'uploadedAt', 'creator',
            'category', 'tags', 'aspect_ratio','isReel','comments','isLiked'
        ]

    def get_thumbnail(self, obj):
        request = self.context.get('request')
        if obj.thumbnail:
            return request.build_absolute_uri(obj.thumbnail.url)
        return None

    def get_videoUrl(self, obj):
        request = self.context.get('request')
        if obj.video_file:
            return request.build_absolute_uri(obj.video_file.url)
        return None

    def get_duration(self, obj):
        if not obj.duration:
            return "00:00"  
        total_seconds = int(obj.duration.total_seconds())
        minutes, seconds = divmod(total_seconds, 60)
        return f"{minutes}:{seconds:02d}"
    
    def get_isLiked(self, obj):
        request = self.context.get('request')
        user = self.context.get('user')
        
        # Debug: Log the context to help diagnose issues
        print(f"[DEBUG] get_isLiked - Context: {self.context.keys()}")
        print(f"[DEBUG] get_isLiked - Request user: {getattr(request, 'user', None)}")
        print(f"[DEBUG] get_isLiked - User from context: {user}")
        
        profile = None
        
        # First try to get user from request (for APIView)
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            profile = request.user.profile
            print(f"[DEBUG] Using profile from request.user: {profile.id}")
        # Then try to get user from context (for @api_view)
        elif user and hasattr(user, 'is_authenticated') and user.is_authenticated:
            # Check if user is already a Profile instance
            if hasattr(user, 'profile'):
                profile = user.profile
                print(f"[DEBUG] Using profile from context user: {profile.id}")
            else:
                # User might already be a Profile instance
                profile = user
                print(f"[DEBUG] Using context user as profile: {profile.id}")
        
        if not profile:
            print("[DEBUG] No authenticated user found")
            return False
            
        print(f"[DEBUG] Checking like for video {obj.id} and profile {profile.id}")
        return Like.objects.filter(
            user=profile,
            video=obj
        ).exists()

    def get_views(self, obj):
        # Use the views_count field that we're updating in record_view
        views = getattr(obj, 'views_count', 0)
        if views >= 1000000:
            return f"{views/1000000:.1f}M"
        elif views >= 1000:
            return f"{views/1000:.1f}K"
        return str(views)

    def get_likes(self, obj):
        like_count = Like.objects.filter(video=obj).count()
        if like_count >= 1000:
            return f"{like_count / 1000:.1f}K"
        return str(like_count)

    def get_comments(self, obj):
        comment_count = obj.comments.count()  # Using related_name from Comment model
        return comment_count

    def get_uploadedAt(self, obj):
        return timesince(obj.upload_timestamp or timezone.now()) + " ago"

    def get_creator(self, obj):
        profile = obj.creator  # since creator is a Profile
        request = self.context.get('request')
        
        # Check if current user follows this creator
        is_current_user_follow = False
        if request and request.user.is_authenticated:
            from .models import Follow
            is_current_user_follow = Follow.objects.filter(
                follower=request.user.profile,
                following=profile
            ).exists()
        
        # Get the actual follower count from the database to ensure it's up-to-date
        from .models import Follow
        subscriber_count = Follow.objects.filter(following=profile).count()
        
        return {
            "id": profile.id,
            "name": profile.user.username if profile.user else profile.user.email,
            "avatar": request.build_absolute_uri(profile.avatar.url) if profile.avatar else None,
            "subscribers": subscriber_count,
            "following": profile.following_count,
            "tier": profile.subscription_tier or "free",
            "isVerified": profile.user.is_staff or False,
            "bio": profile.bio or "",
            "is_current_user_follow": is_current_user_follow,
        }

    def get_tags(self, obj):
        return list(obj.tags.values_list('name', flat=True))





from .models import Comment, CommentLike

from .models import Comment, CommentLike
from accounts.models import Profile


class MentionUserSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='display_name', read_only=True)
    class Meta:
        model = Profile
        fields = ["id", "name", "avatar"]


class CommentSerializer(serializers.ModelSerializer):
    user = MentionUserSerializer(read_only=True)
    mentions = MentionUserSerializer(many=True, read_only=True)
    replies = serializers.SerializerMethodField()
    likes = serializers.IntegerField(source="likes_count", read_only=True)
    videoId = serializers.UUIDField(source="video.id", read_only=True)
    parentCommentId = serializers.IntegerField(source="parent.id", allow_null=True, required=False)
    isLiked = serializers.SerializerMethodField()  

    class Meta:
        model = Comment
        fields = [
            "id", "user", "videoId", "parent",
            "content", "mentions", "likes",
            "created_at", "replies", "timestamp",
            "parentCommentId", "isLiked" 
        ]
        read_only_fields = ["id", "user", "videoId", "likes", "created_at", "replies", "isLiked"]

    def get_replies(self, obj):
        replies = obj.replies.all()
        return CommentSerializer(replies, many=True, context=self.context).data

    def get_isLiked(self, obj):
        """Check if current user has liked this comment"""
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return CommentLike.objects.filter(user=request.user.profile, comment=obj).exists()
        return False

    def create(self, validated_data):
        request = self.context["request"]
        user_profile = request.user.profile

        mentions_ids = request.data.get("mentions", [])
        mentions = Profile.objects.filter(id__in=mentions_ids)

        comment = Comment.objects.create(
            user=user_profile,
            video=validated_data["video"],
            parent=validated_data.get("parent"),
            content=validated_data["content"],
            timestamp=validated_data.get("timestamp")  
        )
        if mentions.exists():
            comment.mentions.set(mentions)
        return comment



class FollowUnfollowProfileSerializer(serializers.ModelSerializer):
    is_following = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        fields = [
            "id", "display_name", "avatar", "bio", "followers_count",
            "following_count", "is_following"
        ]

    def get_is_following(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return Follow.objects.filter(
                follower=request.user.profile,
                following=obj
            ).exists()
        return False