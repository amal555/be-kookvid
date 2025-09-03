import os
import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import FileExtensionValidator
from django.conf import settings
from accounts.models import Profile
import mutagen
from mutagen.mp3 import MP3
from mutagen.wave import WAVE
from mutagen.oggvorbis import OggVorbis
from mutagen.flac import FLAC

User = get_user_model()

def music_upload_path(instance, filename):    
    return f'music/{instance.uploaded_by.id}/{filename}'

class Genre(models.Model):
    name = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Artist(models.Model):
    name = models.CharField(max_length=200)
    bio = models.TextField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='artists/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Album(models.Model):
    title = models.CharField(max_length=200)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='albums')
    release_date = models.DateField()
    cover_art = models.ImageField(upload_to='album_covers/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.artist.name}"

class Music(models.Model):
    title = models.CharField(max_length=200)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE, related_name='tracks')
    album = models.ForeignKey(Album, on_delete=models.SET_NULL, null=True, blank=True, related_name='tracks')
    genre = models.ManyToManyField(Genre, blank=True, related_name='tracks')
    audio_file = models.FileField(
        upload_to=music_upload_path,
        validators=[FileExtensionValidator(allowed_extensions=['mp3', 'wav', 'm4a', 'flac', 'ogg'])]
    )
    duration = models.PositiveIntegerField(help_text="Duration in seconds", default=0)
    bitrate = models.PositiveIntegerField(help_text="Bitrate in kbps", null=True, blank=True)
    sample_rate = models.PositiveIntegerField(help_text="Sample rate in Hz", null=True, blank=True)
    plays_count = models.PositiveIntegerField(default=0)
    likes_count = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='uploaded_tracks')
    is_explicit = models.BooleanField(default=False)
    is_private = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.title} - {self.artist.name}"
    
    def increment_play_count(self):
        self.plays_count += 1
        self.save(update_fields=['plays_count'])
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None or self.audio_file  # Check if new or audio file is being updated
        super().save(*args, **kwargs)
        
        # Extract metadata when a new file is uploaded or updated
        if is_new and self.audio_file:
            self._extract_metadata()
            # Save again to update the metadata fields
            update_fields = ['duration', 'bitrate', 'sample_rate', 'updated_at']
            super().save(update_fields=update_fields)
    
    def _extract_metadata(self):
        """Extract metadata from the audio file."""
        try:
            file_path = self.audio_file.path
            ext = os.path.splitext(file_path)[1].lower()
            
            audio = None
            if ext == '.mp3':
                audio = MP3(file_path)
            elif ext == '.wav':
                audio = WAVE(file_path)
            elif ext == '.ogg':
                audio = OggVorbis(file_path)
            elif ext == '.flac':
                audio = FLAC(file_path)
            
            if audio:
                # Extract duration
                if hasattr(audio.info, 'length'):
                    self.duration = int(audio.info.length)
                
                # Extract bitrate
                if hasattr(audio.info, 'bitrate'):
                    self.bitrate = audio.info.bitrate // 1000  # Convert to kbps
                
                # Extract sample rate
                if hasattr(audio.info, 'sample_rate'):
                    self.sample_rate = audio.info.sample_rate
                
                # You can extract more metadata here if needed
                # For example, if you want to extract ID3 tags:
                # if hasattr(audio, 'tags') and 'TIT2' in audio.tags:
                #     self.title = str(audio.tags['TIT2'])
                
        except Exception as e:
            print(f"Error extracting metadata: {e}")
            # Don't raise the exception to prevent save() from failing

class Playlist(models.Model):
    VISIBILITY_CHOICES = [
        ('public', 'Public'),
        ('private', 'Private'),
        ('followers', 'Followers Only'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    owner = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='playlists')
    tracks = models.ManyToManyField(Music, through='PlaylistItem', related_name='playlists')
    cover_image = models.ImageField(upload_to='playlist_covers/', blank=True, null=True)
    is_public = models.BooleanField(default=True)
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default='public')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.title} - {self.owner.user.username}"
    
    @property
    def duration(self):
        return sum(item.music.duration for item in self.playlist_items.all())
    
    @property
    def track_count(self):
        return self.playlist_items.count()

class PlaylistItem(models.Model):
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, related_name='playlist_items')
    music = models.ForeignKey(Music, on_delete=models.CASCADE, related_name='playlist_items')
    position = models.PositiveIntegerField(default=0)
    added_at = models.DateTimeField(auto_now_add=True)
    added_by = models.ForeignKey(Profile, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        ordering = ['position']
        unique_together = ['playlist', 'music']
    
    def __str__(self):
        return f"{self.music.title} in {self.playlist.title}"

class MusicLike(models.Model):
    user = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='music_likes')
    music = models.ForeignKey(Music, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'music']
    
    def __str__(self):
        return f"{self.user.user.username} likes {self.music.title}"

class RecentlyPlayed(models.Model):
    user = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='recently_played')
    music = models.ForeignKey(Music, on_delete=models.CASCADE, related_name='recently_played_by')
    played_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-played_at']
        verbose_name_plural = 'Recently Played'
    
    def __str__(self):
        return f"{self.user.user.username} played {self.music.title}"
