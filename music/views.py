from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, JSONParser
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.contrib.contenttypes.models import ContentType

from .models import (
    Genre, Artist, Album, Music, 
    Playlist, PlaylistItem, MusicLike, RecentlyPlayed
)
from .serializers import (
    GenreSerializer, ArtistSerializer, AlbumSerializer, 
    MusicSerializer, PlaylistSerializer, PlaylistItemSerializer,
    MusicLikeSerializer, RecentlyPlayedSerializer, MusicUploadSerializer
)
from accounts.models import Profile

class GenreViewSet(viewsets.ModelViewSet):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']

class ArtistViewSet(viewsets.ModelViewSet):
    queryset = Artist.objects.all()
    serializer_class = ArtistSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']

class AlbumViewSet(viewsets.ModelViewSet):
    queryset = Album.objects.all()
    serializer_class = AlbumSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'artist__name']
    ordering_fields = ['release_date', 'created_at']

class MusicViewSet(viewsets.ModelViewSet):
    queryset = Music.objects.all()
    serializer_class = MusicSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'artist__name', 'album__title', 'genres__name']
    ordering_fields = ['title', 'plays_count', 'likes_count', 'created_at']
    
    def get_serializer_class(self):
        if self.action == 'upload':
            return MusicUploadSerializer
        return MusicSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by privacy
        if not self.request.user.is_authenticated:
            queryset = queryset.filter(is_private=False)
        elif not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(is_private=False) | 
                Q(uploaded_by__user=self.request.user)
            )
        
        # Filter by query params
        artist = self.request.query_params.get('artist')
        if artist:
            queryset = queryset.filter(artist_id=artist)
            
        album = self.request.query_params.get('album')
        if album:
            queryset = queryset.filter(album_id=album)
            
        genre = self.request.query_params.get('genre')
        if genre:
            queryset = queryset.filter(genres__id=genre)
            
        return queryset.distinct()
    
    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user.profile)
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        music = self.get_object()
        like, created = MusicLike.objects.get_or_create(
            user=request.user.profile,
            music=music
        )
        
        if not created:
            like.delete()
            music.likes_count = max(0, music.likes_count - 1)
        else:
            music.likes_count += 1
        music.save()
        
        return Response({'status': 'success', 'liked': created})
    
    @action(detail=True, methods=['post'])
    def play(self, request, pk=None):
        music = self.get_object()
        music.increment_play_count()
        
        # Record in recently played
        RecentlyPlayed.objects.create(
            user=request.user.profile,
            music=music
        )
        
        return Response({'status': 'success', 'plays': music.plays_count})
    
    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, JSONParser])
    def upload(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            music = serializer.save(uploaded_by=request.user.profile)
            # Here you would typically process the audio file (extract duration, etc.)
            return Response(
                MusicSerializer(music, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class PlaylistViewSet(viewsets.ModelViewSet):
    serializer_class = PlaylistSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        # Prefetch related data to optimize queries
        return Playlist.objects.filter(
            Q(owner=user.profile) | 
            Q(is_public=True)
        ).prefetch_related(
            'playlist_items',
            'playlist_items__music',
            'playlist_items__music__artist',
            'playlist_items__music__album',
            'playlist_items__music__genre'
        ).distinct()
    
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user.profile)
    
    @action(detail=True, methods=['post'])
    def add_track(self, request, pk=None):
        playlist = self.get_object()
        music_id = request.data.get('music_id')
        
        if not music_id:
            return Response(
                {'error': 'music_id is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            music = Music.objects.get(id=music_id)
        except Music.DoesNotExist:
            return Response(
                {'error': 'Music not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if track already in playlist
        if PlaylistItem.objects.filter(playlist=playlist, music=music).exists():
            return Response(
                {'error': 'Track already in playlist'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get the next position
        position = PlaylistItem.objects.filter(playlist=playlist).count()
        
        # Add track to playlist
        PlaylistItem.objects.create(
            playlist=playlist,
            music=music,
            position=position,
            added_by=request.user.profile
        )
        
        return Response({'status': 'success'})
    
    @action(detail=True, methods=['post'])
    def remove_track(self, request, pk=None):
        playlist = self.get_object()
        music_id = request.data.get('music_id')
        
        if not music_id:
            return Response(
                {'error': 'music_id is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Remove track from playlist
        PlaylistItem.objects.filter(
            playlist=playlist,
            music_id=music_id
        ).delete()
        
        # Reorder remaining tracks
        for i, item in enumerate(PlaylistItem.objects.filter(playlist=playlist).order_by('position')):
            if item.position != i:
                item.position = i
                item.save()
        
        return Response({'status': 'success'})

class RecentlyPlayedViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RecentlyPlayedSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return RecentlyPlayed.objects.filter(user=self.request.user.profile)
    
    def list(self, request, *args, **kwargs):
        # Get unique recently played tracks (most recent first)
        recent_tracks = self.get_queryset()\
            .order_by('-played_at')\
            .distinct('music')
        
        # Limit to last 50 unique tracks
        recent_tracks = recent_tracks[:50]
        
        serializer = self.get_serializer(recent_tracks, many=True)
        return Response(serializer.data)
