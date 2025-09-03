# music/management/commands/import_music.py
import os
from django.core.management.base import BaseCommand
from django.core.files import File
from music.models import Music, Artist, Album, Genre
from accounts.models import Profile
from django.conf import settings

class Command(BaseCommand):
    help = 'Import music files from a directory'

    def add_arguments(self, parser):
        parser.add_argument('directory', type=str, help='Path to the directory containing music files')
        parser.add_argument('--user_id', type=int, help='ID of the user who is uploading the files', required=True)
        parser.add_argument('--artist', type=str, help='Artist name (will be created if not exists)', required=True)
        parser.add_argument('--album', type=str, help='Album name (optional)')
        parser.add_argument('--genre', type=str, help='Genre name (will be created if not exists)')

    def handle(self, *args, **options):
        directory = options['directory']
        user_id = options['user_id']
        artist_name = options['artist']
        album_name = options.get('album')
        genre_name = options.get('genre')

        # Get or create artist
        artist, _ = Artist.objects.get_or_create(name=artist_name)

        # Get or create album if provided
        album = None
        if album_name:
            album, _ = Album.objects.get_or_create(
                title=album_name,
                artist=artist,
                defaults={'release_date': '2000-01-01'}
            )

        # Get or create genre if provided
        genre = None
        if genre_name:
            genre, _ = Genre.objects.get_or_create(name=genre_name)

        # Get user profile
        try:
            profile = Profile.objects.get(user_id=user_id)
        except Profile.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User with ID {user_id} does not exist'))
            return

        # Supported file extensions
        valid_extensions = ['.mp3', '.wav', '.m4a', '.flac', '.ogg']

        # Process files in the directory
        for filename in os.listdir(directory):
            file_path = os.path.join(directory, filename)
            if os.path.isfile(file_path) and os.path.splitext(filename)[1].lower() in valid_extensions:
                try:
                    # Create music entry
                    title = os.path.splitext(filename)[0]  # Use filename as title
                    
                    with open(file_path, 'rb') as f:
                        music = Music(
                            title=title,
                            artist=artist,
                            album=album,
                            uploaded_by=profile
                        )
                        music.audio_file.save(filename, File(f), save=True)
                        
                        # Add genre if provided
                        if genre:
                            music.genre.add(genre)
                            
                        music.save()
                    
                    self.stdout.write(self.style.SUCCESS(f'Successfully imported {filename}'))
                    
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Error importing {filename}: {str(e)}'))