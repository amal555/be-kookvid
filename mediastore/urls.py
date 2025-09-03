from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import VideoUploadView, follow_user, toggle_video_like, trending_categories, similar_videos, VideoListView, CommentDeleteView, CommentListCreateView, CommentLikeToggleView, ReelsVideoListView, trending_video, VideoViewSet
from .views import track_video_interaction

# Create a router for viewset
router = DefaultRouter()
router.register(r'videos', VideoViewSet, basename='video')
urlpatterns = [
    # Include viewset URLs
    path('api/', include(router.urls)),
    
    # Video view tracking endpoints
    path('get_video/<uuid:pk>/view', VideoViewSet.as_view({'post': 'view'}), name='track-video-view'),
    path('get_video/<uuid:pk>/', VideoViewSet.as_view({'get': 'get_view_count'}), name='get-video-views'),
    path('reels_video/<uuid:pk>/view', VideoViewSet.as_view({'post': 'track_reel_view'}), name='track-reel-view'),
    path('reels_video/<uuid:pk>/', VideoViewSet.as_view({'get': 'get_reel_view_count'}), name='get-reel-views'),
    
    # Existing URLs
    path('upload_video/', VideoUploadView.as_view(), name='video-upload'),
    path('get_video_list/', VideoListView.as_view(), name='video-list'),
    path('get_reels_videos/', ReelsVideoListView.as_view(), name='video-list'),
    path('trending_video', trending_video, name='trending-video'),
    path('similar-videos/', similar_videos, name='similar-videos'),
    path('trending_video/categories', trending_categories, name='trending-categories'),
    #comments
    path("comments/create", CommentListCreateView.as_view(), name="comments-list-create"),
    path("comments/like_toggle", CommentLikeToggleView.as_view(), name="comment-like-toggle"),
    path("comments/", CommentListCreateView.as_view(), name="comments-list-create"),
    path("comments/<int:pk>", CommentDeleteView.as_view(), name="comment-delete"),
    path("comments/<int:pk>", CommentListCreateView.as_view(), name="comment-update"),
    # path("toggle_follow_unfollow", FollowToggleView.as_view(), name="follow-toggle"),
    path('users/<str:identifier>/follow', follow_user, name='follow_user'),
    path('like_video', toggle_video_like, name='toggle_video_like'),
    path('video-interactions', track_video_interaction, name='track-video-interaction'),

]
