from django.contrib import admin
from .models import (
    Genre, Artist, Album, Music,
    Playlist, PlaylistItem, MusicLike, RecentlyPlayed
)

class GenreAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)
    list_filter = ('created_at',)

class ArtistAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name', 'bio')
    list_filter = ('created_at',)

class AlbumAdmin(admin.ModelAdmin):
    list_display = ('title', 'artist', 'release_date', 'created_at')
    search_fields = ('title', 'artist__name')
    list_filter = ('release_date', 'created_at')
    raw_id_fields = ('artist',)

class MusicAdmin(admin.ModelAdmin):
    list_display = ('title', 'artist', 'duration_formatted', 'plays_count', 'likes_count', 'is_private', 'created_at')
    search_fields = ('title', 'artist__name', 'album__title')
    list_filter = ('is_explicit', 'is_private', 'created_at')
    raw_id_fields = ('artist', 'album')
    filter_horizontal = ('genre',)
    exclude = ('uploaded_by',)  # Hide the uploaded_by field from the form
    
    def get_readonly_fields(self, request, obj=None):
        # Make uploaded_by read-only if the object already exists
        if obj:
            return ('uploaded_by',)
        return ()
    
    def save_model(self, request, obj, form, change):
        if not obj.pk:  # Only for new objects
            obj.uploaded_by = request.user.profile
        super().save_model(request, obj, form, change)
    
    def duration_formatted(self, obj):
        minutes = obj.duration // 60
        seconds = obj.duration % 60
        return f"{minutes}:{seconds:02d}"
    duration_formatted.short_description = 'Duration'
    duration_formatted.admin_order_field = 'duration'


class PlaylistItemInline(admin.TabularInline):
    model = PlaylistItem
    extra = 1
    raw_id_fields = ('music', 'added_by')

class PlaylistAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'track_count', 'duration_formatted', 'is_public', 'visibility', 'created_at')
    search_fields = ('title', 'owner__user__username', 'description')
    list_filter = ('is_public', 'visibility', 'created_at')
    raw_id_fields = ('owner',)
    inlines = [PlaylistItemInline]
    
    def duration_formatted(self, obj):
        total_seconds = obj.duration
        if total_seconds is None:
            return "0:00"
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes}:{seconds:02d}"
    duration_formatted.short_description = 'Duration'
    
    def track_count(self, obj):
        return obj.playlist_items.count()
    track_count.short_description = 'Tracks'

class MusicLikeAdmin(admin.ModelAdmin):
    list_display = ('user', 'music', 'created_at')
    search_fields = ('user__user__username', 'music__title')
    list_filter = ('created_at',)
    raw_id_fields = ('user', 'music')

class RecentlyPlayedAdmin(admin.ModelAdmin):
    list_display = ('user', 'music', 'played_at')
    search_fields = ('user__user__username', 'music__title')
    list_filter = ('played_at',)
    raw_id_fields = ('user', 'music')

# Register models
admin.site.register(Genre, GenreAdmin)
admin.site.register(Artist, ArtistAdmin)
admin.site.register(Album, AlbumAdmin)
admin.site.register(Music, MusicAdmin)
admin.site.register(Playlist, PlaylistAdmin)
admin.site.register(MusicLike, MusicLikeAdmin)
admin.site.register(RecentlyPlayed, RecentlyPlayedAdmin)



























# music/admin.py
from django.contrib import admin
from django import forms
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.conf import settings
import os
from music.models import Music, Artist, Album, Genre
from accounts.models import Profile

class MusicAdminForm(forms.ModelForm):
    class Meta:
        model = Music
        fields = '__all__'

class MusicAdmin(admin.ModelAdmin):
    list_display = ('title', 'artist', 'duration_formatted', 'bitrate', 'sample_rate', 'uploaded_by', 'created_at')
    list_filter = ('artist', 'album', 'genre', 'created_at')
    search_fields = ('title', 'artist__name', 'album__title')
    readonly_fields = ('duration', 'bitrate', 'sample_rate')
    filter_horizontal = ('genre',)
    form = MusicAdminForm
    
    change_list_template = 'admin/music/music/change_list.html'
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'import-music/',
                self.admin_site.admin_view(self.import_music),
                name='import-music',
            ),
        ]
        return custom_urls + urls
    
    def import_music(self, request):
        if request.method == 'POST':
            uploaded_files = request.FILES.getlist('music_files')
            artist_id = request.POST.get('artist')
            album_id = request.POST.get('album')
            genre_ids = request.POST.getlist('genre')
            
            try:
                artist = Artist.objects.get(id=artist_id)
                album = Album.objects.get(id=album_id) if album_id else None
                genres = Genre.objects.filter(id__in=genre_ids)
                
                for uploaded_file in uploaded_files:
                    try:
                        # Save the file temporarily
                        fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, 'temp'))
                        filename = fs.save(uploaded_file.name, uploaded_file)
                        temp_file = os.path.join(settings.MEDIA_ROOT, 'temp', filename)
                        
                        # Create music entry
                        title = os.path.splitext(uploaded_file.name)[0]
                        music = Music(
                            title=title,
                            artist=artist,
                            album=album,
                            uploaded_by=request.user.profile
                        )
                        
                        with open(temp_file, 'rb') as f:
                            music.audio_file.save(uploaded_file.name, f, save=True)
                        
                        if genres:
                            music.genre.set(genres)
                            
                        music.save()
                        
                        # Clean up temp file
                        if os.path.exists(temp_file):
                            os.remove(temp_file)
                            
                        messages.success(request, f'Successfully imported {uploaded_file.name}')
                        
                    except Exception as e:
                        messages.error(request, f'Error importing {uploaded_file.name}: {str(e)}')
                
                return redirect('..')
                
            except Exception as e:
                messages.error(request, f'Error: {str(e)}')
        
        # Get available artists, albums, and genres for the form
        artists = Artist.objects.all()
        albums = Album.objects.all()
        genres = Genre.objects.all()
        
        context = {
            **self.admin_site.each_context(request),
            'artists': artists,
            'albums': albums,
            'genres': genres,
            'opts': self.model._meta,
            'title': 'Import Music',
        }
        return render(request, 'admin/import_music.html', context)

# Register your models with the custom admin
# admin.site.register(Music, MusicAdmin)
