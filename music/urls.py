from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'genres', views.GenreViewSet)
router.register(r'artists', views.ArtistViewSet)
router.register(r'albums', views.AlbumViewSet)
router.register(r'music', views.MusicViewSet, basename='music')
router.register(r'playlists', views.PlaylistViewSet, basename='playlist')
router.register(r'recently-played', views.RecentlyPlayedViewSet, basename='recently-played')

urlpatterns = [
    path('', include(router.urls)),
    # Additional endpoints
    path('music/<int:pk>/like/', views.MusicViewSet.as_view({'post': 'like'}), name='music-like'),
    path('music/<int:pk>/play/', views.MusicViewSet.as_view({'post': 'play'}), name='music-play'),
    path('music/upload/', views.MusicViewSet.as_view({'post': 'upload'}), name='music-upload'),
    path('playlists/<int:pk>/add-track/', views.PlaylistViewSet.as_view({'post': 'add_track'}), name='playlist-add-track'),
    path('playlists/<int:pk>/remove-track/', views.PlaylistViewSet.as_view({'post': 'remove_track'}), name='playlist-remove-track'),
]
