# from rest_framework import viewsets, status
# # from rest_framework.decorators import action
# from rest_framework.response import Response
# # from django.db.models import Q

# # class VideoViewSet(viewsets.ModelViewSet):
# #     queryset = Video.objects.all()
# #     serializer_class = VideoSerializer
    
# #     @action(detail=False, methods=['get'])
# #     def reels(self, request):
# #         reels = Video.objects.filter(is_reel=True).order_by('-created_at')
# #         serializer = self.get_serializer(reels, many=True)
# #         return Response(serializer.data)
    
# #     @action(detail=False, methods=['get'])
# #     def trending(self, request):
# #         trending = Video.objects.order_by('-views', '-likes_count')[:20]
# #         serializer = self.get_serializer(trending, many=True)
# #         return Response(serializer.data)
    
# #     @action(detail=True, methods=['post'])
# #     def like(self, request, pk=None):
# #         video = self.get_object()
# #         user = request.user
# #         like, created = Like.objects.get_or_create(user=user, video=video)
        
# #         if not created:
# #             like.delete()
# #             video.likes_count -= 1
# #             liked = False
# #         else:
# #             video.likes_count += 1
# #             liked = True
        
# #         video.save()
# #         return Response({'liked': liked, 'likes_count': video.likes_count})

# # class UserViewSet(viewsets.ModelViewSet):
# #     queryset = CustomUser.objects.all()
# #     serializer_class = UserSerializer
    
# #     @action(detail=True, methods=['post'])
# #     def follow(self, request, pk=None):
# #         user_to_follow = self.get_object()
# #         current_user = request.user
        
# #         follow, created = Follow.objects.get_or_create(
# #             follower=current_user,
# #             following=user_to_follow
# #         )
        
# #         if not created:
# #             follow.delete()
# #             user_to_follow.followers_count -= 1
# #             current_user.following_count -= 1
# #             following = False
# #         else:
# #             user_to_follow.followers_count += 1
# #             current_user.following_count += 1
# #             following = True
        
# #         user_to_follow.save()
# #         current_user.save()
# #         return Response({'following': following})


# from django.http import HttpResponse

# def home(request):
#     return HttpResponse("Welcome to the Media Store!")

# from rest_framework import generics, permissions
# from .serializers import VideoUploadSerializer, VideoDetailSerializer
# from .models import Video ,Follow
# from .pagination import CustomPageNumberPagination

# class VideoUploadView(generics.CreateAPIView):
#     queryset = Video.objects.all()
#     serializer_class = VideoUploadSerializer
#     permission_classes = [permissions.IsAuthenticated]

#     def create(self, request, *args, **kwargs):
#         serializer = self.get_serializer(data=request.data)

#         if not serializer.is_valid():
#             # Debug in console
#             print("Video upload validation errors:", serializer.errors)
#             return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#         serializer.save(creator=request.user.profile)
#         return Response(serializer.data, status=status.HTTP_201_CREATED)


# class VideoListView(generics.ListAPIView):
#     queryset = Video.objects.filter(is_reel=False).order_by('-upload_timestamp')
#     serializer_class = VideoDetailSerializer
#     permission_classes = [permissions.AllowAny]
#     pagination_class = CustomPageNumberPagination


# class ReelsVideoListView(generics.ListAPIView):
#     queryset = Video.objects.filter(is_reel=True).order_by('-upload_timestamp')
#     serializer_class = VideoDetailSerializer
#     permission_classes = [permissions.AllowAny]
#     pagination_class = CustomPageNumberPagination

# from .models import Comment, CommentLike
# # from .serializers import CommentSerializer, CommentLikeSerializer

# from django.shortcuts import get_object_or_404
# from .models import Comment, CommentLike, Video
# from accounts.models import Profile
# from .serializers import CommentSerializer


# class CommentListCreateView(generics.ListCreateAPIView):
#     """
#     GET → List comments for a given video
#     POST → Create a comment or reply
#     """
#     serializer_class = CommentSerializer
#     permission_classes = [permissions.IsAuthenticatedOrReadOnly]

#     def get_queryset(self):
#         """List comments for a specific video"""
#         video_id = self.request.query_params.get("videoId") or self.request.query_params.get("video_id")
#         if not video_id:
#             return Comment.objects.none()
#         return Comment.objects.filter(video_id=video_id, parent__isnull=True).order_by("-created_at")

#     def list(self, request, *args, **kwargs):
#         """Custom list method to add pagination structure for FE"""
#         queryset = self.get_queryset()

#         page = self.paginate_queryset(queryset)
#         if page is not None:
#             serializer = self.get_serializer(page, many=True)
#             return self.get_paginated_response({
#                 "comments": serializer.data,
#                 "pagination": {
#                     "page": int(request.query_params.get("page", 1)),
#                     "limit": int(request.query_params.get("limit", self.paginator.page_size)),
#                     "total": queryset.count()
#                 }
#             })

#         serializer = self.get_serializer(queryset, many=True)
#         return Response({
#             "comments": serializer.data,
#             "pagination": {
#                 "page": 1,
#                 "limit": len(serializer.data),
#                 "total": queryset.count()
#             }
#         })

#     def create(self, request, *args, **kwargs):
#         """
#         Create a new comment or reply.
#         Top-level:
#         {
#             "video_id": "<uuid>",
#             "content": "string",
#             "mentions": [1, 2]
#         }

#         Reply:
#         {
#             "parent": "<comment_id>",
#             "content": "string",
#             "mentions": [1, 2]
#         }
#         """
#         video_id = request.data.get("video_id")
#         parent_id = request.data.get("parent")
#         parent_comment = None

#         # If reply: get video from parent comment
#         if parent_id:
#             parent_comment = get_object_or_404(Comment, id=parent_id)
#             video = parent_comment.video
#         else:
#             if not video_id:
#                 return Response({"error": "video_id is required for top-level comments"},
#                                 status=status.HTTP_400_BAD_REQUEST)
#             video = get_object_or_404(Video, id=video_id)

#         serializer = self.get_serializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         serializer.save(
#             user=request.user.profile,
#             video=video,
#             parent=parent_comment
#         )
#         return Response(serializer.data, status=status.HTTP_201_CREATED)

#     def update(self, request, *args, **kwargs):
#             comment = self.get_object()
#             # Only owner can edit
#             if comment.user != request.user.profile:
#                 return Response({"error": "You can only edit your own comments."},
#                                 status=status.HTTP_403_FORBIDDEN)

#             serializer = self.get_serializer(comment, data=request.data, partial=True)
#             serializer.is_valid(raise_exception=True)
#             serializer.save()
#             return Response({"comment": serializer.data, "message": "Comment updated successfully."})

# from rest_framework.views import APIView

# class CommentLikeToggleView(APIView):
#     permission_classes = [permissions.IsAuthenticated]

#     def post(self, request):
#         comment_id = request.data.get("comment_id")
#         comment = get_object_or_404(Comment, id=comment_id)
#         user = request.user.profile

#         like_obj, created = CommentLike.objects.get_or_create(user=user, comment=comment)

#         if not created:
#             # Unlike
#             like_obj.delete()
#             comment.likes_count = CommentLike.objects.filter(comment=comment).count()
#             comment.save(update_fields=["likes_count"])
#             return Response({
#                 "message": "Unliked",
#                 "likes": comment.likes_count,
#                 "isLiked": False  # 
#             }, status=status.HTTP_200_OK)

#         # Like
#         comment.likes_count = CommentLike.objects.filter(comment=comment).count()
#         comment.save(update_fields=["likes_count"])
#         return Response({
#             "message": "Liked",
#             "likes": comment.likes_count,
#             "isLiked": True  # 
#         }, status=status.HTTP_201_CREATED)



# class CommentDeleteView(generics.DestroyAPIView):
#     queryset = Comment.objects.all()
#     permission_classes = [permissions.IsAuthenticated]  # Only logged-in users

#     def delete(self, request, *args, **kwargs):
#         comment = get_object_or_404(Comment, id=kwargs["pk"])

#         # Optional: Restrict so only comment owner can delete
#         if comment.user != request.user.profile:
#             return Response({"error": "You can only delete your own comments."},
#                             status=status.HTTP_403_FORBIDDEN)

#         comment.delete()
#         return Response({"message": "Comment deleted successfully."}, status=status.HTTP_204_NO_CONTENT)



# # class FollowToggleView(APIView):
# #     permission_classes = [permissions.IsAuthenticated]

# #     def post(self, request):
# #         follower = request.user.profile
# #         creator_id = request.data.get("creator_id")
# #         action = request.data.get("action")

# #         if not creator_id:
# #             return Response({"error": "creator_id is required"}, status=status.HTTP_400_BAD_REQUEST)
# #         if action not in ["follow", "unfollow"]:
# #             return Response({"error": "Invalid action"}, status=status.HTTP_400_BAD_REQUEST)

# #         following = get_object_or_404(Profile, id=creator_id)

# #         if follower == following:
# #             return Response({"error": "You cannot follow yourself."}, status=status.HTTP_400_BAD_REQUEST)

# #         if action == "follow":
# #             follow_obj, created = Follow.objects.get_or_create(follower=follower, following=following)
# #             if created:
# #                 following.followers_count += 1
# #                 follower.following_count += 1
# #                 following.save(update_fields=["followers_count"])
# #                 follower.save(update_fields=["following_count"])
# #             return Response({"success": True, "message": "Followed"}, status=status.HTTP_200_OK)

# #         elif action == "unfollow":
# #             deleted, _ = Follow.objects.filter(follower=follower, following=following).delete()
# #             if deleted:
# #                 following.followers_count = max(0, following.followers_count - 1)
# #                 follower.following_count = max(0, follower.following_count - 1)
# #                 following.save(update_fields=["followers_count"])
# #                 follower.save(update_fields=["following_count"])
# #             return Response({"success": True, "message": "Unfollowed"}, status=status.HTTP_200_OK)


# from rest_framework.decorators import api_view, permission_classes
# from rest_framework.permissions import IsAuthenticated

# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def follow_user(request, user_id):
#     try:
#         target_user = Profile.objects.get(id=user_id)
#     except Profile.DoesNotExist:
#         return Response({"message": "User not found"}, status=status.HTTP_404_NOT_FOUND)

#     current_user = request.user.profile

#     if target_user == current_user:
#         return Response({"message": "You cannot follow yourself"}, status=status.HTTP_400_BAD_REQUEST)

#     # Check if already following
#     follow_instance = Follow.objects.filter(follower=current_user, following=target_user).first()

#     if follow_instance:
#         # Unfollow
#         follow_instance.delete()
#         is_following = False
#     else:
#         # Follow
#         Follow.objects.create(follower=current_user, following=target_user)
#         is_following = True

#     # Get updated follower count
#     follower_count = Follow.objects.filter(following=target_user).count()

#     return Response({
#         "message": "Followed successfully" if is_following else "Unfollowed successfully",
#         "isFollowing": is_following,
#         "followerCount": follower_count
#     }, status=status.HTTP_200_OK)

# from django.views.decorators.http import require_POST
# from django.contrib.auth.decorators import login_required
# from django.views.decorators.csrf import csrf_exempt
# from .models import Video, Like

# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def toggle_video_like(request):
#     video_id = request.data.get('videoId')
#     action = request.data.get('action')

#     if not video_id or not action:
#         return Response({"success": False, "message": "Missing videoId or action"}, status=400)

#     try:
#         with transaction.atomic():
#             # Use select_for_update to lock the video row during the transaction
#             video = Video.objects.select_for_update().get(id=video_id)
#             profile = request.user.profile
#             is_liked = False
#             message = ""

#             if action == "like":
#                 like, created = Like.objects.get_or_create(user=profile, video=video)
#                 if created:
#                     # Use update with F() to atomically increment the counter
#                     Video.objects.filter(id=video_id).update(likes_count=F('likes_count') + 1)
                    
#                     if video.creator != profile:
#                         Notification.objects.create(
#                             recipient=video.creator,
#                             sender=profile,
#                             type="like",
#                             title="New Like",
#                             message=f"{profile.user.username or 'Someone'} liked your video",
#                             related_video=video
#                         )
#                 is_liked = True
#                 message = "Liked successfully"

#             elif action == "unlike":
#                 deleted, _ = Like.objects.filter(user=profile, video=video).delete()
#                 if deleted:
#                     # Use update with F() to atomically decrement the counter
#                     Video.objects.filter(id=video_id).update(likes_count=F('likes_count') - 1)
#                     message = "Unliked successfully"
#                 else:
#                     message = "You have not liked this video"
#             else:
#                 return Response({"success": False, "message": "Invalid action"}, status=400)

#             # Get fresh values from database
#             video.refresh_from_db()
#             like_count = video.likes_count
            
#     except Video.DoesNotExist:
#         return Response({"success": False, "message": "Video not found"}, status=404)
#     except Exception as e:
#         return Response({"success": False, "message": str(e)}, status=500)
    
#     # Format like count
#     formatted_likes = f"{like_count / 1000:.1f}K" if like_count >= 1000 else str(like_count)

#     return Response({
#         "success": True,
#         "isLiked": is_liked,
#         "totalLikes": formatted_likes,
#         "message": message
#     })
from rest_framework import status, generics, permissions
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.http import HttpResponse

from django.db import transaction
from accounts.models import Profile
from .models import Video, Follow, Comment, CommentLike, Like
from .serializers import VideoUploadSerializer, VideoDetailSerializer, CommentSerializer
from .pagination import CustomPageNumberPagination
from notifications.models import Notification   # 

from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta
from django.db.models import F, FloatField
from django.db.models.functions import Coalesce

def home(request):
    return HttpResponse("Welcome to the Media Store!")

# Helper to get display name
def get_display_name(user):
    """Return Profile.display_name if set, else User email."""
    if hasattr(user, "profile") and user.profile.display_name:
        return user.profile.display_name
    return user.email


# ------------------- VIDEO UPLOAD -------------------
class VideoUploadView(generics.CreateAPIView):
    queryset = Video.objects.all()
    serializer_class = VideoUploadSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        video = serializer.save(creator=request.user.profile)

        # Notify followers
        followers = Follow.objects.filter(following=request.user.profile).select_related("follower")
        for follow in followers:
            Notification.objects.create(
                recipient=follow.follower,
                sender=request.user.profile,
                type="video",
                title="New Video",
                message=f"{get_display_name(request.user)} uploaded a new video",
                related_video=video,
                related_user=request.user.profile,
                avatar=request.user.profile.avatar.url if request.user.profile.avatar else None,
                video_thumbnail=video.thumbnail.url if video.thumbnail else None,
            )

        return Response(serializer.data, status=status.HTTP_201_CREATED)
# ------------------- VIDEO LIST -------------------
# In kookvid/mediastore/views.py

class VideoListView(APIView):
    permission_classes = [permissions.AllowAny]
    pagination_class = CustomPageNumberPagination

    def get_queryset(self):
        queryset = Video.objects.all().order_by('-created_at')
        return queryset

    def get(self, request, *args, **kwargs):
        try:
            queryset = self.get_queryset()
            page = self.paginate_queryset(queryset)
            
            if page is not None:
                serializer = VideoDetailSerializer(
                    page, 
                    many=True,
                    context={
                        'request': request,
                        'user': request.user  # Pass user to serializer context
                    }
                )
                return self.get_paginated_response(serializer.data)
            
            serializer = VideoDetailSerializer(
                queryset, 
                many=True,
                context={
                    'request': request,
                    'user': request.user  # Pass user to serializer context
                }
            )
            return Response(serializer.data)
        
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @property
    def paginator(self):
        if not hasattr(self, '_paginator'):
            if self.pagination_class is None:
                self._paginator = None
            else:
                self._paginator = self.pagination_class()
        return self._paginator

    def paginate_queryset(self, queryset):
        if self.paginator is None:
            return None
        return self.paginator.paginate_queryset(queryset, self.request, view=self)

    def get_paginated_response(self, data):
        assert self.paginator is not None
        return self.paginator.get_paginated_response(data)


# In kookvid/mediastore/views.py

class ReelsVideoListView(APIView):
    permission_classes = [permissions.AllowAny]
    pagination_class = CustomPageNumberPagination

    def get_queryset(self):
        return Video.objects.filter(is_reel=True).order_by('-created_at')

    def get(self, request, *args, **kwargs):
        try:
            queryset = self.get_queryset()
            page = self.paginate_queryset(queryset)
            
            if page is not None:
                serializer = VideoDetailSerializer(
                    page, 
                    many=True,
                    context={
                        'request': request,
                        'user': request.user  # Pass user to serializer context
                    }
                )
                return self.get_paginated_response(serializer.data)
            
            serializer = VideoDetailSerializer(
                queryset, 
                many=True,
                context={
                    'request': request,
                    'user': request.user  # Pass user to serializer context
                }
            )
            return Response(serializer.data)
        
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @property
    def paginator(self):
        if not hasattr(self, '_paginator'):
            if self.pagination_class is None:
                self._paginator = None
            else:
                self._paginator = self.pagination_class()
        return self._paginator

    def paginate_queryset(self, queryset):
        if self.paginator is None:
            return None
        return self.paginator.paginate_queryset(queryset, self.request, view=self)

    def get_paginated_response(self, data):
        assert self.paginator is not None
        return self.paginator.get_paginated_response(data)


# ------------------- COMMENTS -------------------

class CommentListCreateView(generics.ListCreateAPIView):
    """
    GET → List comments for a given video
    POST → Create a comment or reply (with notifications)
    """
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        """List comments for a specific video"""
        video_id = self.request.query_params.get("videoId") or self.request.query_params.get("video_id")
        if not video_id:
            return Comment.objects.none()
        return Comment.objects.filter(video_id=video_id, parent__isnull=True).order_by("-created_at")

    def list(self, request, *args, **kwargs):
        """Custom list method with pagination"""
        queryset = self.get_queryset()

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response({
                "comments": serializer.data,
                "pagination": {
                    "page": int(request.query_params.get("page", 1)),
                    "limit": int(request.query_params.get("limit", self.paginator.page_size)),
                    "total": queryset.count()
                }
            })

        serializer = self.get_serializer(queryset, many=True)
        return Response({
            "comments": serializer.data,
            "pagination": {
                "page": 1,
                "limit": len(serializer.data),
                "total": queryset.count()
            }
        })

    def create(self, request, *args, **kwargs):
        """
        Create a new comment or reply, and send notifications.
        """
        video_id = request.data.get("video_id")
        parent_id = request.data.get("parent")
        parent_comment = None

        # If reply → inherit video from parent comment
        if parent_id:
            parent_comment = get_object_or_404(Comment, id=parent_id)
            video = parent_comment.video
        else:
            if not video_id:
                return Response(
                    {"error": "video_id is required for top-level comments"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            video = get_object_or_404(Video, id=video_id)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Save comment
        comment = serializer.save(
            user=request.user.profile,
            video=video,
            parent=parent_comment
        )

        # Pick best available display name
        display_name = (
            request.user.profile.display_name
            or f"{request.user.first_name} {request.user.last_name}".strip()
            or request.user.email
        )

        # Create notifications
        if parent_comment:  
            # Reply → notify parent comment owner
            if parent_comment.user != request.user.profile:
                Notification.objects.create(
                    recipient=parent_comment.user,             # Profile
                    sender=request.user.profile,               # Profile
                    type="comment",
                    title="New reply to your comment",
                    message=f"{display_name} replied: {comment.content}",
                    related_video=video,
                    related_user=request.user.profile,
                )
        else:
            # Top-level comment → notify video creator
            if video.creator != request.user.profile:
                Notification.objects.create(
                    recipient=video.creator,                   # Profile
                    sender=request.user.profile,               # Profile
                    type="comment",
                    title="New comment on your video",
                    message=f"{display_name} commented: {comment.content}",
                    related_video=video,
                    related_user=request.user.profile,
                )

        return Response(serializer.data, status=status.HTTP_201_CREATED)
            
    def update(self, request, *args, **kwargs):
        comment = self.get_object()
        # Only owner can edit
        if comment.user != request.user.profile:
            return Response({"error": "You can only edit your own comments."},
                            status=status.HTTP_403_FORBIDDEN)

        serializer = self.get_serializer(comment, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"comment": serializer.data, "message": "Comment updated successfully."})

# ------------------- COMMENT LIKE -------------------
class CommentLikeToggleView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        comment_id = request.data.get("comment_id")
        comment = get_object_or_404(Comment, id=comment_id)
        user = request.user.profile

        like_obj, created = CommentLike.objects.get_or_create(user=user, comment=comment)

        if not created:
            # Unlike
            like_obj.delete()
            comment.likes_count = CommentLike.objects.filter(comment=comment).count()
            comment.save(update_fields=["likes_count"])
            return Response({
                "message": "Unliked",
                "likes": comment.likes_count,
                "isLiked": False
            }, status=status.HTTP_200_OK)

        # Like
        comment.likes_count = CommentLike.objects.filter(comment=comment).count()
        comment.save(update_fields=["likes_count"])

        # Create notification only if user is not liking their own comment
        if comment.user != user:
            Notification.objects.create(
                recipient=comment.user,           # comment owner
                sender=user,                      # the liker
                type="like",                      # notification type
                title="New Comment Like ",
                message=f"{user.user.phone} liked your comment",  # Using phone number since username is not available
                related_video=comment.video,      # optional (helps to link back)
                related_user=user                 # optional (who liked)
            )

        return Response({
            "message": "Liked",
            "likes": comment.likes_count,
            "isLiked": True
        }, status=status.HTTP_201_CREATED)
# ------------------- COMMENT DELETE -------------------
class CommentDeleteView(generics.DestroyAPIView):
    queryset = Comment.objects.all()
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, *args, **kwargs):
        comment = get_object_or_404(Comment, id=kwargs["pk"])
        if comment.user != request.user.profile:
            return Response({"error": "You can only delete your own comments."}, status=status.HTTP_403_FORBIDDEN)
        comment.delete()
        return Response({"message": "Comment deleted successfully."}, status=status.HTTP_204_NO_CONTENT)


# ------------------- FOLLOW -------------------
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def follow_user(request, identifier):   # identifier can be id or email
    try:
        if str(identifier).isdigit():
            # lookup by Profile.id
            target_profile = Profile.objects.get(id=int(identifier))
        else:
            # lookup by related User.email
            target_profile = Profile.objects.get(user__username__iexact=identifier)
    except Profile.DoesNotExist:
        return Response({"message": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    current_profile = request.user.profile
    if target_profile == current_profile:
        return Response({"message": "You cannot follow yourself"}, status=status.HTTP_400_BAD_REQUEST)

    follow_instance = Follow.objects.filter(follower=current_profile, following=target_profile).first()
    actor_name = get_display_name(request.user)

    if follow_instance:
        follow_instance.delete()
        is_following = False
        # Decrement counts
        target_profile.followers_count = max(0, target_profile.followers_count - 1)
        current_profile.following_count = max(0, current_profile.following_count - 1)
    else:
        Follow.objects.create(follower=current_profile, following=target_profile)
        is_following = True
        # Increment counts
        target_profile.followers_count += 1
        current_profile.following_count += 1

    # Save both profiles
    target_profile.save()
    current_profile.save()

    if is_following:
        # Notify target user only on follow (not on unfollow)
        notification = Notification.objects.create(
            user=target_profile.user,  # The user being followed (User instance)
            sender=request.user,       # The user who is following (User instance)
            message=f"{request.user.username} started following you!",
            notification_type='follow'
        )
    subscriber_count = Follow.objects.filter(following=target_profile).count()
    return Response({
        "message": "Followed successfully" if is_following else "Unfollowed successfully",
        "isFollowing": is_following,
        "followerCount": subscriber_count
    }, status=status.HTTP_200_OK)
# ------------------- VIDEO LIKE -------------------

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def toggle_video_like(request):
    video_id = request.data.get('videoId')
    action = request.data.get('action')

    if not video_id or not action:
        return Response({"success": False, "message": "Missing videoId or action"}, status=400)

    try:
        with transaction.atomic():
            # Use select_for_update to lock the video row during the transaction
            video = Video.objects.select_for_update().get(id=video_id)
            profile = request.user.profile
            is_liked = False
            message = ""

            if action == "like":
                like, created = Like.objects.get_or_create(user=profile, video=video)
                if created:
                    # Use update with F() to atomically increment the counter
                    Video.objects.filter(id=video_id).update(likes_count=F('likes_count') + 1)
                    
                    notification = Notification.objects.create(
                        user=video.creator.user,  # Access the User instance through the profile
                        sender=profile.user,  # The user who liked the video
                        message=f"{profile.user.username} liked your video: {video.title}",
                        notification_type='like',
                        related_video=video
                    )
                is_liked = True
                message = "Liked successfully"

            elif action == "unlike":
                deleted, _ = Like.objects.filter(user=profile, video=video).delete()
                if deleted:
                    # Use update with F() to atomically decrement the counter
                    Video.objects.filter(id=video_id).update(likes_count=F('likes_count') - 1)
                    message = "Unliked successfully"
                else:
                    message = "You have not liked this video"
            else:
                return Response({"success": False, "message": "Invalid action"}, status=400)

            # Get fresh values from database
            video.refresh_from_db()
            like_count = video.likes_count
            
    except Video.DoesNotExist:
        return Response({"success": False, "message": "Video not found"}, status=404)
    except Exception as e:
        return Response({"success": False, "message": str(e)}, status=500)
    
    # Format like count
    formatted_likes = f"{like_count / 1000:.1f}K" if like_count >= 1000 else str(like_count)

    return Response({
        "success": True,
        "isLiked": is_liked,
        "totalLikes": formatted_likes,
        "message": message
    })
# ------------------- TRENDING VIDEOS -------------------
@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def trending_video(request):
    """Return trending videos with ranking and score.

    Query params:
    - category: string (default 'all')
    - timeframe: one of ['day','week','month','year','all'] (default 'week')
    - limit: int (default 20)
    - page: int (default 1)
    - region: optional (currently ignored)
    """
    category = (request.query_params.get("category") or "all").strip().lower()
    timeframe = (request.query_params.get("timeframe") or "week").strip().lower()
    limit = int(request.query_params.get("limit", 20))
    page = int(request.query_params.get("page", 1))

    qs = Video.objects.all()

    # Filter by category (unless 'all')
    if category and category != "all":
        qs = qs.filter(category=category)

    # Filter by timeframe
    now = timezone.now()
    since = None
    if timeframe in ("day", "daily"):
        since = now - timedelta(days=1)
    elif timeframe in ("week", "weekly"):
        since = now - timedelta(weeks=1)
    elif timeframe in ("month", "monthly"):
        since = now - timedelta(days=30)
    elif timeframe in ("year", "yearly"):
        since = now - timedelta(days=365)
    # else: all time

    if since is not None:
        qs = qs.filter(upload_timestamp__gte=since)

    # Compute a simple trend score
    qs = (
        qs.annotate(
            views_i=Coalesce(F("views"), 0),
            likes_i=Coalesce(F("likes_count"), 0),
            comments_i=Coalesce(F("comments_count"), 0),
            shares_i=Coalesce(F("shares_count"), 0),
        )
        .annotate(
            trend_score=F("views_i") * 0.6
            + F("likes_i") * 2.0
            + F("comments_i") * 1.5
            + F("shares_i") * 3.0
        )
        .order_by("-trend_score", "-created_at")
    )

    paginator = Paginator(qs, limit)
    current_page = paginator.get_page(page)

    # Serialize base fields, then enrich each with rank/score
    base_data = VideoDetailSerializer(current_page, many=True, context={"request": request}).data
    videos = []
    start_rank = (current_page.number - 1) * limit

    # Iterate in the same order as queryset page
    for idx, video_obj in enumerate(current_page.object_list):
        data = base_data[idx]
        videos.append({
            "id": str(data.get("id")),
            "title": data.get("title"),
            "thumbnail": data.get("thumbnail"),
            "duration": data.get("duration"),
            "views": data.get("views"),
            "uploadedAt": data.get("uploadedAt"),
            "creator": data.get("creator"),
            "likes": data.get("likes"),
            "comments": data.get("comments"),
            "category": data.get("category"),
            "trending_rank": start_rank + idx + 1,
            "trend_score": float(video_obj.trend_score or 0.0),
            "isReel": data.get("isReel", False),
            "tags": data.get("tags", []),
        })

    return Response({
        "success": True,
        "videos": videos,
        "total": paginator.count,
        "hasMore": current_page.has_next(),
        "category": category,
        "timeframe": timeframe,
    }, status=status.HTTP_200_OK)



# In kookvid/mediastore/views.py
from django.db.models import Q, Count
from rest_framework.decorators import api_view, permission_classes
from rest_framework import status
from rest_framework.response import Response
from django.core.paginator import Paginator
from .models import Video, Tag
from .models import Like  # Add this with other imports

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def similar_videos(request):
    try:
        # Get query parameters
        video_id = request.query_params.get('videoId')
        limit = int(request.query_params.get('limit', 10))
        user_id = request.query_params.get('userId')
        category = request.query_params.get('category')
        tags = request.query_params.get('tags', '').split(',') if 'tags' in request.query_params else []
        
        if not video_id:
            return Response(
                {"message": "videoId is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            current_video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            return Response(
                {"message": "Video not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Base queryset - exclude the current video
        queryset = Video.objects.exclude(id=video_id)
        
        # Filter by category if provided
        if category:
            queryset = queryset.filter(category=category)
        
        # Filter by tags if provided
        if tags and tags[0]:  # Check if tags list is not empty
            tag_filter = Q()
            for tag in tags:
                tag_filter |= Q(tags__name__iexact=tag.strip())
            queryset = queryset.filter(tag_filter).distinct()
        
        # If no category or tags, use the current video's category
        if not category and not (tags and tags[0]):
            queryset = queryset.filter(category=current_video.category)
        
        # Annotate with match score (number of matching tags)
        queryset = queryset.annotate(
            match_score=Count('tags', filter=Q(tags__in=current_video.tags.all()))
        ).order_by('-match_score', '-views', '-created_at')
        
        # Pagination
        paginator = Paginator(queryset, limit)
        page = int(request.query_params.get('page', 1))
        videos_page = paginator.get_page(page)
        
        # Serialize the results
        videos_data = []
        for video in videos_page:
            videos_data.append({
                'id': str(video.id),
                'title': video.title,
                'thumbnail': request.build_absolute_uri(video.thumbnail.url) if video.thumbnail else None,
                'duration': str(video.duration).split('.')[0] if video.duration else '0:00',
                'views': f"{video.views:,}",
                'uploadedAt': video.upload_timestamp.strftime('%Y-%m-%dT%H:%M:%SZ') if video.upload_timestamp else None,
                'creator': {
                    'id': str(video.creator.id),
                    'name': video.creator.display_name or video.creator.user.username,
                    'avatar': request.build_absolute_uri(video.creator.avatar.url) if video.creator.avatar else None,
                    'isVerified': video.creator.user.is_staff
                },
                'likes': f"{Like.objects.filter(video=video).count():,}",
                'isReel': video.is_reel
            })
        
        return Response({
            'success': True,
            'videos': videos_data,
            'total': paginator.count,
            'hasMore': videos_page.has_next()
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'videos': [],
            'total': 0,
            'hasMore': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



# In kookvid/mediastore/views.py
from django.db.models import Count, F, ExpressionWrapper, FloatField
from django.db.models.functions import Coalesce
from django.db.models import Sum  

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def trending_categories(request):
    """Get trending categories with count and score.
    
    Returns:
        {
            "success": bool,
            "categories": [{
                "name": str,
                "count": int,
                "trending_score": float
            }],
            "error?": str
        }
    """
    try:
        # Get timeframe parameter (optional, default to 'week')
        timeframe = request.query_params.get('timeframe', 'week').lower()
        
        # Calculate time threshold based on timeframe
        now = timezone.now()
        if timeframe == 'day':
            since = now - timedelta(days=1)
        elif timeframe == 'month':
            since = now - timedelta(days=30)
        elif timeframe == 'year':
            since = now - timedelta(days=365)
        else:  # default to week
            since = now - timedelta(weeks=1)
        
        # Query to get categories with video counts and engagement metrics
        categories = (
            Video.objects
            .filter(upload_timestamp__gte=since)
            .values('category')
            .annotate(
                count=Count('id'),
                total_views=Coalesce(Sum('views'), 0),
                total_likes=Coalesce(Sum('likes_count'), 0),
                total_comments=Coalesce(Sum('comments_count'), 0),
                total_shares=Coalesce(Sum('shares_count'), 0)
            )
            .filter(count__gt=0)  # Only include categories with videos
            .annotate(
                # Calculate trending score (adjust weights as needed)
                trending_score=ExpressionWrapper(
                    (F('total_views') * 0.5 + 
                     F('total_likes') * 1.5 + 
                     F('total_comments') * 2.0 + 
                     F('total_shares') * 2.5) / 100.0,
                    output_field=FloatField()
                )
            )
            .order_by('-trending_score')[:10]  # Get top 10 trending
        )
        
        # Format the response
        result = {
            'success': True,
            'categories': [
                {
                    'name': cat['category'],
                    'count': cat['count'],
                    'trending_score': round(float(cat['trending_score']), 1)
                }
                for cat in categories
            ]
        }
        
        # If no categories found, return some defaults
        if not result['categories']:
            result['categories'] = [
                {'name': 'cooking', 'count': 145, 'trending_score': 92.5},
                {'name': 'lifestyle', 'count': 89, 'trending_score': 88.2},
                {'name': 'travel', 'count': 67, 'trending_score': 85.1},
                {'name': 'tech', 'count': 123, 'trending_score': 83.4},
                {'name': 'fitness', 'count': 98, 'trending_score': 81.7}
            ]
        
        return Response(result)
        
    except Exception as e:
        # Return mock data on error (matching your FE fallback)
        return Response({
            'success': False,
            'categories': [
                {'name': 'cooking', 'count': 145, 'trending_score': 92.5},
                {'name': 'lifestyle', 'count': 89, 'trending_score': 88.2},
                {'name': 'travel', 'count': 67, 'trending_score': 85.1},
                {'name': 'tech', 'count': 123, 'trending_score': 83.4},
                {'name': 'fitness', 'count': 98, 'trending_score': 81.7}
            ],
            'error': str(e)
        }, status=500)


from rest_framework.decorators import api_view, permission_classes, authentication_classes, action
from rest_framework.response import Response
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from .models import Video
from django.db.models import F
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

@permission_classes([IsAuthenticated])
class VideoViewSet(viewsets.ViewSet):
    """ViewSet for handling video-related operations including view tracking"""
    
    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action in ['get_view_count', 'get_reel_view_count']:
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    @action(detail=True, methods=['post'])
    def view(self, request, pk=None):
        """Track a video view for the authenticated user"""
        video = get_object_or_404(Video, id=pk)
        
        # Check if user has already viewed this video in the current session
        session_key = f'viewed_video_{video.id}'
        if not request.session.get(session_key, False):
            # Record the view
            video.record_view(request.user.profile)
            request.session[session_key] = True
            request.session.modified = True
        
        return Response({
            'success': True,
            'views': video.views_count
        })
    
    @action(detail=True, methods=['get'])
    def get_view_count(self, request, pk=None):
        """Get the view count for a video (public endpoint)"""
        video = get_object_or_404(Video, id=pk, is_reel=False)
        return Response({
            'success': True,
            'views': video.views_count
        })
    
    @action(detail=True, methods=['get'], url_path='reel/view-count')
    def get_reel_view_count(self, request, pk=None):
        """Get the view count for a reel (public endpoint)"""
        video = get_object_or_404(Video, id=pk, is_reel=True)
        return Response({
            'success': True,
            'views': video.views_count
        })
    
    @action(detail=True, methods=['post'], url_path='reel/view')
    def track_reel_view(self, request, pk=None):
        """Track a view for a reel video"""
        video = get_object_or_404(Video, id=pk, is_reel=True)
        
        # Check if user has already viewed this reel in the current session
        session_key = f'viewed_reel_{video.id}'
        if not request.session.get(session_key, False):
            # Record the view
            video.record_view(request.user.profile)
            request.session[session_key] = True
            request.session.modified = True
        
        return Response({
            'success': True,
            'views': video.views_count
        })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def track_video_interaction(request):
    """
    Track user interactions with videos (view, like, share, comment, complete)
    """
    try:
        data = request.data
        video_id = data.get('videoId')
        interaction_type = data.get('interactionType')
        metadata = data.get('metadata', {})
        
        # Validate required fields
        if not video_id or not interaction_type:
            return Response(
                {"error": "videoId and interactionType are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate interaction type
        valid_interactions = ['view', 'like', 'share', 'comment', 'complete']
        if interaction_type not in valid_interactions:
            return Response(
                {"error": f"Invalid interactionType. Must be one of: {', '.join(valid_interactions)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            return Response(
                {"error": "Video not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create the interaction
        interaction = VideoInteraction.objects.create(
            user=request.user.profile,
            video=video,
            interaction_type=interaction_type,
            metadata=metadata,
            timestamp=timezone.now()
        )
        
        # Update video stats based on interaction type
        if interaction_type == 'view':
            video.views_count += 1
        elif interaction_type == 'like':
            video.likes_count += 1
        video.save()
        
        return Response({"success": True}, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Error tracking video interaction: {str(e)}")
        return Response(
            {"success": False, "error": "Failed to track interaction"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )