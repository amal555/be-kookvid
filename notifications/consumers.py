import json
import jwt
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from .models import Notification

User = get_user_model()

class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')
        
        # If user is not authenticated, close the connection
        if not self.user or self.user.is_anonymous:
            await self.close()
            return
            
        self.room_group_name = f'notifications_{self.user.id}'
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()
        
        # Send any unread notifications on connect
        await self.send_unread_notifications()

    async def disconnect(self, close_code):
        # Leave room group if user was authenticated
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        try:
            text_data_json = json.loads(text_data)
            action = text_data_json.get('action')
            
            if action == 'mark_as_read' and hasattr(self, 'user') and not self.user.is_anonymous:
                notification_id = text_data_json.get('notification_id')
                await self.mark_notification_as_read(notification_id)
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON format'
            }))
        except Exception as e:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': str(e)
            }))

    async def send_notification(self, event):
        notification = event['notification']
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'notification': notification
        }))

    async def send_unread_notifications(self):
        """Send all unread notifications to the WebSocket."""
        notifications = await self.get_unread_notifications()
        for notification in notifications:
            await self.send(text_data=json.dumps({
                'type': 'notification',
                'id': str(notification.id),  # Convert UUID to string
                'message': notification.message,
                'is_read': notification.is_read,
                'created_at': notification.created_at.isoformat(),
                'notification_type': notification.notification_type,
                'sender': {
                    'id': str(notification.sender.id) if notification.sender else None,
                    'username': notification.sender.username if notification.sender else None
                } if notification.sender else None,
                'related_video': {
                    'id': str(notification.related_video.id),
                    'title': notification.related_video.title
                } if notification.related_video else None
            }))

    @database_sync_to_async
    def get_unread_notifications(self):
        return list(Notification.objects.filter(
            user=self.user,
            is_read=False
        ).select_related('sender', 'related_video'))  # Changed to return model instances

    @database_sync_to_async
    def mark_notification_as_read(self, notification_id):
        try:
            notification = Notification.objects.get(id=notification_id, user=self.user)
            notification.is_read = True
            notification.save()
            return True
        except Notification.DoesNotExist:
            return False
