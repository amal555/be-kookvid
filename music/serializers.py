from rest_framework import serializers
from .models import (
    Genre, Artist, Album, Music, 
    Playlist, PlaylistItem, MusicLike, RecentlyPlayed
)
from accounts.serializers import ProfileSerializer

class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ['id', 'name', 'created_at']

class ArtistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Artist
        fields = ['id', 'name', 'bio', 'profile_picture', 'created_at']

class AlbumSerializer(serializers.ModelSerializer):
    artist = ArtistSerializer(read_only=True)
    artist_id = serializers.PrimaryKeyRelatedField(
        queryset=Artist.objects.all(),
        source='artist',
        write_only=True
    )
    
    class Meta:
        model = Album
        fields = ['id', 'title', 'artist', 'artist_id', 'release_date', 'cover_art', 'created_at']

class MusicSerializer(serializers.ModelSerializer):
    artist = ArtistSerializer(read_only=True)
    artist_id = serializers.PrimaryKeyRelatedField(
        queryset=Artist.objects.all(),
        source='artist',
        write_only=True
    )
    album = AlbumSerializer(read_only=True)
    album_id = serializers.PrimaryKeyRelatedField(
        queryset=Album.objects.all(),
        source='album',
        write_only=True,
        required=False,
        allow_null=True
    )
    genres = GenreSerializer(many=True, read_only=True)
    genre_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Genre.objects.all(),
        source='genre',
        write_only=True,
        required=False
    )
    uploaded_by = ProfileSerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = Music
        fields = [
            'id', 'title', 'artist', 'artist_id', 'album', 'album_id', 
            'genres', 'genre_ids', 'audio_file', 'duration', 'plays_count',
            'likes_count', 'uploaded_by', 'is_explicit', 'is_private',
            'created_at', 'updated_at', 'is_liked'
        ]
        read_only_fields = ['plays_count', 'likes_count', 'uploaded_by', 'created_at', 'updated_at']
    
    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            return obj.likes.filter(user=request.user.profile).exists()
        return False

class PlaylistItemSerializer(serializers.ModelSerializer):
    music = MusicSerializer(read_only=True)
    music_id = serializers.PrimaryKeyRelatedField(
        queryset=Music.objects.all(),
        source='music',
        write_only=True
    )
    
    class Meta:
        model = PlaylistItem
        fields = ['id', 'playlist', 'music', 'music_id', 'position', 'added_at', 'added_by']
        read_only_fields = ['playlist', 'added_at', 'added_by']

class PlaylistItemListSerializer(serializers.ModelSerializer):
    """Simplified serializer for listing playlist items with music details"""
    music = MusicSerializer()
    
    class Meta:
        model = PlaylistItem
        fields = ['id', 'music', 'position', 'added_at']
        read_only_fields = fields

class PlaylistSerializer(serializers.ModelSerializer):
    owner = ProfileSerializer(read_only=True)
    tracks = serializers.SerializerMethodField()
    duration = serializers.IntegerField(read_only=True)
    track_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Playlist
        fields = [
            'id', 'title', 'description', 'owner', 'tracks', 'cover_image',
            'is_public', 'visibility', 'created_at', 'updated_at', 'duration', 'track_count'
        ]
        read_only_fields = ['owner', 'created_at', 'updated_at']
    
    def get_tracks(self, obj):
        # Get all playlist items ordered by position
        items = obj.playlist_items.select_related('music', 'music__artist', 'music__album').order_by('position')
        return PlaylistItemListSerializer(items, many=True, context=self.context).data

    def create(self, validated_data):
        tracks_data = validated_data.pop('tracks', [])
        playlist = Playlist.objects.create(**validated_data)
        
        for i, track_data in enumerate(tracks_data):
            PlaylistItem.objects.create(
                playlist=playlist,
                music=track_data['music'],
                position=i,
                added_by=self.context['request'].user.profile
            )
        
        return playlist

class MusicLikeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MusicLike
        fields = ['id', 'user', 'music', 'created_at']
        read_only_fields = ['user', 'created_at']

class RecentlyPlayedSerializer(serializers.ModelSerializer):
    music = MusicSerializer(read_only=True)
    
    class Meta:
        model = RecentlyPlayed
        fields = ['id', 'user', 'music', 'played_at']
        read_only_fields = ['user', 'played_at']

class MusicUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Music
        fields = [
            'title', 'artist_id', 'album_id', 'genre_ids', 
            'audio_file', 'is_explicit', 'is_private'
        ]
        extra_kwargs = {
            'audio_file': {'required': True}
        }
