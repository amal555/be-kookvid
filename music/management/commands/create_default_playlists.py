from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db.models import Q
from music.models import Playlist, Music, Genre
from accounts.models import Profile

class Command(BaseCommand):
    help = 'Creates default playlists for different languages'

    def handle(self, *args, **options):
        # Get or create an admin user to own the playlists
        User = get_user_model()
        
        # First try to get an existing admin user
        admin_user = User.objects.filter(is_superuser=True).first()
        
        if not admin_user:
            # If no admin exists, create one with a unique phone number
            try:
                admin_user = User.objects.create_superuser(
                    username='admin',
                    email='admin@example.com',
                    password='admin123',
                    phone='1234567890'  # Default phone number
                )
                self.stdout.write(self.style.SUCCESS('Created admin user'))
            except Exception as e:
                # If default phone exists, try with a different one
                try:
                    admin_user = User.objects.create_superuser(
                        username='admin',
                        email='admin@example.com',
                        password='admin123',
                        phone=f'12345678{User.objects.count()}'  # Unique phone
                    )
                    self.stdout.write(self.style.SUCCESS('Created admin user with alternative phone'))
                except Exception as e:
                    admin_user = User.objects.filter(is_superuser=True).first()
                    if not admin_user:
                        self.stderr.write(f"Error creating admin user: {str(e)}")
                        return
        
        # Get or create the admin profile
        admin_profile, _ = Profile.objects.get_or_create(
            user=admin_user,
            defaults={'phone': admin_user.phone} if hasattr(admin_user, 'phone') else {}
        )
        
        # Default playlists data
        default_playlists = [
            {
                'title': 'Malayalam Hits',
                'description': 'Popular Malayalam songs',
                'language': 'Malayalam',
                'is_public': True,
                'visibility': 'public',
                'tracks_query': Q(genre__name__icontains='malayalam') | Q(title__icontains='malayalam')
            },
            {
                'title': 'Hindi Top 50',
                'description': 'Trending Hindi songs',
                'language': 'Hindi',
                'is_public': True,
                'visibility': 'public',
                'tracks_query': Q(genre__name__icontains='hindi') | Q(title__icontains='hindi')
            },
            {
                'title': 'Tamil Melodies',
                'description': 'Best of Tamil music',
                'language': 'Tamil',
                'is_public': True,
                'visibility': 'public',
                'tracks_query': Q(genre__name__icontains='tamil') | Q(title__icontains='tamil')
            },
            {
                'title': 'English Pop',
                'description': 'Popular English pop songs',
                'language': 'English',
                'is_public': True,
                'visibility': 'public',
                'tracks_query': Q(genre__name__icontains='pop') | Q(title__icontains='pop')
            },
            {
                'title': 'Punjabi Beats',
                'description': 'Best of Punjabi music',
                'language': 'Punjabi',
                'is_public': True,
                'visibility': 'public',
                'tracks_query': Q(genre__name__icontains='punjabi') | Q(title__icontains='punjabi')
            },
        ]

        # Create or update playlists
        for playlist_data in default_playlists:
            try:
                # Get or create the genre for the language
                genre, _ = Genre.objects.get_or_create(
                    name=playlist_data['language'],
                    defaults={'name': playlist_data['language']}
                )
                
                # Create or update the playlist
                playlist, created = Playlist.objects.update_or_create(
                    title=playlist_data['title'],
                    owner=admin_profile,
                    defaults={
                        'description': playlist_data['description'],
                        'is_public': playlist_data['is_public'],
                        'visibility': playlist_data['visibility']
                    }
                )
                
                # Add tracks to the playlist
                tracks = Music.objects.filter(playlist_data['tracks_query']).distinct()[:50]  # Limit to 50 tracks
                
                # Clear existing tracks if updating
                if not created:
                    playlist.tracks.clear()
                
                # Add tracks to playlist
                for i, track in enumerate(tracks, start=1):
                    playlist.tracks.add(track, through_defaults={'position': i, 'added_by': admin_profile})
                
                # Add the language genre to tracks that don't have it
                for track in tracks:
                    if genre not in track.genre.all():
                        track.genre.add(genre)
                
                status = self.style.SUCCESS('Created') if created else self.style.WARNING('Updated')
                self.stdout.write(f"{status} playlist: {playlist.title} with {tracks.count()} tracks")
                
            except Exception as e:
                self.stderr.write(f"Error creating playlist {playlist_data['title']}: {str(e)}")
        
        self.stdout.write(self.style.SUCCESS('Successfully created/updated default playlists'))
