import json
import uuid
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from django.db import transaction
from .models import Conversation, Message, Room, RoomParticipant, RoomMessage, RoomView
from accounts.models import Profile
from .presence import presence
from django.contrib.auth import get_user_model
from datetime import datetime

User = get_user_model()


@database_sync_to_async
def get_profile_by_user(user):
    try:
        return user.profile
    except Profile.DoesNotExist:
        return None


@database_sync_to_async
def profile_in_conversation(profile, conversation_id):
    if not profile:
        return False
    return Conversation.objects.filter(id=conversation_id, participants=profile).exists()


@database_sync_to_async
def save_message(conversation_id, sender, body):
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        return Message.objects.create(conversation=conversation, sender=sender, body=body)
    except Conversation.DoesNotExist:
        return None


@database_sync_to_async
def mark_messages_read(conversation_id, excluding_profile):
    Message.objects.filter(conversation_id=conversation_id, is_read=False)\
        .exclude(sender=excluding_profile).update(is_read=True)


@database_sync_to_async
def get_room(room_id):
    try:
        return Room.objects.get(id=room_id, is_active=True)
    except Room.DoesNotExist:
        return None

@database_sync_to_async
def get_room_participant(room, user):
    try:
        return RoomParticipant.objects.get(room=room, user=user, left_at__isnull=True)
    except RoomParticipant.DoesNotExist:
        return None

@database_sync_to_async
def create_room_participant(room, user, is_moderator=False):
    return RoomParticipant.objects.create(
        room=room,
        user=user,
        is_moderator=is_moderator
    )

@database_sync_to_async
def save_room_message(room, sender, message_type, content):
    return RoomMessage.objects.create(
        room=room,
        sender=sender,
        message_type=message_type,
        content=content
    )

@database_sync_to_async
def update_participant_status(participant, **updates):
    for key, value in updates.items():
        setattr(participant, key, value)
    participant.save(update_fields=updates.keys())
    return participant

@database_sync_to_async
def record_room_view(room, user):
    RoomView.objects.update_or_create(
        room=room,
        user=user,
        defaults={'last_viewed': datetime.now()}
    )

class RoomConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.room_id = str(self.scope['url_route']['kwargs']['room_id'])
        self.room_group_name = f'room_{self.room_id}'
        self.user = self.scope['user']
        
        if not self.user.is_authenticated:
            await self.close(code=4401)
            return
            
        self.profile = await get_profile_by_user(self.user)
        if not self.profile:
            await self.close(code=4401)
            return
            
        self.room = await get_room(self.room_id)
        if not self.room:
            await self.close(code=4404)
            return
            
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        # Get or create participant
        self.participant = await get_room_participant(self.room, self.profile)
        if not self.participant:
            is_first = not await RoomParticipant.objects.filter(room=self.room).exists()
            self.participant = await create_room_participant(
                self.room, 
                self.profile,
                is_moderator=is_first  # First participant is moderator
            )
            
        # Mark user as online
        await self.mark_user_online()
        
        await self.accept()
        
        # Notify others about new participant
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'room_participant_joined',
                'participant_id': str(self.participant.id),
                'user_id': str(self.profile.id),
                'username': self.profile.user.username,
                'is_moderator': self.participant.is_moderator,
                'is_muted': self.participant.is_muted,
                'is_video_enabled': self.participant.is_video_enabled,
                'hand_raised': self.participant.hand_raised,
                'timestamp': datetime.now().isoformat()
            }
        )
        
    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name') and hasattr(self, 'channel_name'):
            # Leave room group
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            
            # Mark participant as left
            if hasattr(self, 'participant'):
                await update_participant_status(
                    self.participant,
                    left_at=datetime.now()
                )
                
                # Notify others about participant leaving
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'room_participant_left',
                        'participant_id': str(self.participant.id),
                        'user_id': str(self.profile.id),
                        'username': self.profile.user.username,
                        'timestamp': datetime.now().isoformat()
                    }
                )
                
        # Mark user as offline
        if hasattr(self, 'user') and hasattr(self, 'profile'):
            await self.mark_user_offline()
    
    async def receive_json(self, content, **kwargs):
        message_type = content.get('type')
        
        if message_type == 'chat_message':
            await self.handle_chat_message(content)
        elif message_type == 'toggle_mute':
            await self.handle_toggle_mute(content)
        elif message_type == 'toggle_video':
            await self.handle_toggle_video(content)
        elif message_type == 'raise_hand':
            await self.handle_raise_hand(content)
        elif message_type == 'toggle_recording':
            await self.handle_toggle_recording(content)
        elif message_type == 'screen_share':
            await self.handle_screen_share(content)
    
    async def handle_chat_message(self, content):
        message = await save_room_message(
            self.room,
            self.profile,
            content.get('message_type', 'text'),
            content.get('content', '')
        )
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'room_chat_message',
                'message_id': str(message.id),
                'sender_id': str(self.profile.id),
                'sender_name': self.profile.user.username,
                'message_type': message.message_type,
                'content': message.content,
                'timestamp': message.created_at.isoformat()
            }
        )
    
    async def handle_toggle_mute(self, content):
        is_muted = content.get('is_muted', not self.participant.is_muted)
        await update_participant_status(self.participant, is_muted=is_muted)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'participant_mute_updated',
                'participant_id': str(self.participant.id),
                'user_id': str(self.profile.id),
                'is_muted': is_muted,
                'timestamp': datetime.now().isoformat()
            }
        )
    
    async def handle_toggle_video(self, content):
        is_enabled = content.get('is_enabled', not self.participant.is_video_enabled)
        await update_participant_status(self.participant, is_video_enabled=is_enabled)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'participant_video_updated',
                'participant_id': str(self.participant.id),
                'user_id': str(self.profile.id),
                'is_enabled': is_enabled,
                'timestamp': datetime.now().isoformat()
            }
        )
    
    async def handle_raise_hand(self, content):
        hand_raised = content.get('hand_raised', not self.participant.hand_raised)
        await update_participant_status(self.participant, hand_raised=hand_raised)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'participant_hand_raised',
                'participant_id': str(self.participant.id),
                'user_id': str(self.profile.id),
                'hand_raised': hand_raised,
                'timestamp': datetime.now().isoformat()
            }
        )
    
    async def handle_toggle_recording(self, content):
        if not self.participant.is_moderator:
            return
            
        is_recording = content.get('is_recording', not self.room.is_recording)
        await database_sync_to_async(setattr)(self.room, 'is_recording', is_recording)
        await database_sync_to_async(self.room.save)()
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'room_recording_updated',
                'is_recording': is_recording,
                'updated_by': str(self.profile.id),
                'timestamp': datetime.now().isoformat()
            }
        )
    
    async def handle_screen_share(self, content):
        is_sharing = content.get('is_sharing', False)
        stream_id = content.get('stream_id')
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'participant_screen_share',
                'user_id': str(self.profile.id),
                'is_sharing': is_sharing,
                'stream_id': stream_id if is_sharing else None,
                'timestamp': datetime.now().isoformat()
            }
        )
    
    # WebSocket event handlers
    async def room_chat_message(self, event):
        await self.send_json({
            'type': 'chat_message',
            'message_id': event['message_id'],
            'sender_id': event['sender_id'],
            'sender_name': event['sender_name'],
            'message_type': event['message_type'],
            'content': event['content'],
            'timestamp': event['timestamp'],
            'is_me': event['sender_id'] == str(getattr(self, 'profile', None).id if hasattr(self, 'profile') else None)
        })
    
    async def room_participant_joined(self, event):
        if event['user_id'] != str(getattr(self, 'profile', {}).id):
            await self.send_json({
                'type': 'participant_joined',
                'participant_id': event['participant_id'],
                'user_id': event['user_id'],
                'username': event['username'],
                'is_moderator': event['is_moderator'],
                'is_muted': event['is_muted'],
                'is_video_enabled': event['is_video_enabled'],
                'hand_raised': event['hand_raised'],
                'timestamp': event['timestamp']
            })
    
    async def room_participant_left(self, event):
        await self.send_json({
            'type': 'participant_left',
            'participant_id': event['participant_id'],
            'user_id': event['user_id'],
            'username': event['username'],
            'timestamp': event['timestamp']
        })
    
    async def participant_mute_updated(self, event):
        await self.send_json({
            'type': 'participant_mute_updated',
            'participant_id': event['participant_id'],
            'user_id': event['user_id'],
            'is_muted': event['is_muted'],
            'timestamp': event['timestamp']
        })
    
    async def participant_video_updated(self, event):
        await self.send_json({
            'type': 'participant_video_updated',
            'participant_id': event['participant_id'],
            'user_id': event['user_id'],
            'is_enabled': event['is_enabled'],
            'timestamp': event['timestamp']
        })
    
    async def participant_hand_raised(self, event):
        await self.send_json({
            'type': 'participant_hand_raised',
            'participant_id': event['participant_id'],
            'user_id': event['user_id'],
            'hand_raised': event['hand_raised'],
            'timestamp': event['timestamp']
        })
    
    async def room_recording_updated(self, event):
        await self.send_json({
            'type': 'room_recording_updated',
            'is_recording': event['is_recording'],
            'updated_by': event['updated_by'],
            'timestamp': event['timestamp']
        })
    
    async def participant_screen_share(self, event):
        await self.send_json({
            'type': 'participant_screen_share',
            'user_id': event['user_id'],
            'is_sharing': event['is_sharing'],
            'stream_id': event.get('stream_id'),
            'timestamp': event['timestamp']
        })


class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.conversation_id = str(self.scope["url_route"]["kwargs"]["conversation_id"])
        self.group_name = f"chat_{self.conversation_id}"
        self.user = self.scope["user"]
        self.user_id = str(self.user.id) if self.user.is_authenticated else None

        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return

        self.profile = await get_profile_by_user(user)
        if not self.profile:
            await self.close(code=4401)
            return

        if not await profile_in_conversation(self.profile, self.conversation_id):
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)

        await self.accept()

        # Handle presence tracking
        if self.user_id:
            # Add to presence tracking
            is_first_connection = await self.mark_user_online()
            
            # Send current online users list to the new connection
            online_users = await self.get_online_users()
            await self.send(text_data=json.dumps({
                'type': 'online_users',
                'user_ids': list(online_users)
            }))
            
            # Notify others if this is the first connection from this user
            if is_first_connection:
                await self.channel_layer.group_send(
                    self.group_name,
                    {
                        'type': 'user_online',
                        'user_id': self.user_id,
                    }
                )

    async def disconnect(self, close_code):
        # Handle presence tracking
        if hasattr(self, 'user_id') and self.user_id:
            user_went_offline = await self.mark_user_offline()
            
            # Notify others if this was the last connection for this user
            if user_went_offline:
                await self.channel_layer.group_send(
                    self.group_name,
                    {
                        'type': 'user_offline',
                        'user_id': self.user_id,
                    }
                )
        
        # Leave room group
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def receive_json(self, content, **kwargs):
        msg_type = content.get("type")

        if msg_type == "message":
            body = (content.get("content") or "").strip()
            if not body:
                return

            msg = await save_message(self.conversation_id, self.profile, body)
            if not msg:
                return

            payload = {
                "type": "message",
                "id": str(msg.id),
                "senderId": str(self.profile.id),
                "receiverId": content.get("receiverId"),
                "content": msg.body,
                "timestamp": msg.created_at.isoformat(),
                "senderMobile": getattr(self.profile, "mobile", None),
                "receiverMobile": content.get("receiverMobile"),
            }

            await self.channel_layer.group_send(
                self.group_name, {"type": "broadcast", "payload": payload}
            )

        elif msg_type == "typing":
            payload = {
                "type": "typing",
                "senderId": str(self.profile.id),
                "receiverId": content.get("receiverId"),
                "isTyping": content.get("isTyping", True),
                "timestamp": content.get("timestamp"),
            }
            await self.channel_layer.group_send(
                self.group_name, {"type": "broadcast", "payload": payload}
            )

        elif msg_type == "read":
            await mark_messages_read(self.conversation_id, self.profile)
            payload = {
                "type": "read",
                "senderId": str(self.profile.id),
                "timestamp": content.get("timestamp"),
            }
            await self.channel_layer.group_send(
                self.group_name, {"type": "broadcast", "payload": payload}
            )

        elif msg_type == "user_status":
            payload = {
                "type": "user_status",
                "senderId": str(self.profile.id),
                "status": content.get("status", "online"),
                "timestamp": content.get("timestamp"),
            }
            await self.channel_layer.group_send(
                self.group_name, {"type": "broadcast", "payload": payload}
            )

    # Presence tracking methods
    @database_sync_to_async
    def mark_user_online(self):
        if not hasattr(self, 'user_id') or not self.user_id:
            return False
        return presence.user_connected(self.user_id, self.channel_name)
        
    @database_sync_to_async
    def mark_user_offline(self):
        if not hasattr(self, 'user_id') or not self.user_id:
            return False
        return presence.user_disconnected(self.user_id, self.channel_name)
        
    @database_sync_to_async
    def get_online_users(self):
        return list(presence.get_online_users())

    # WebSocket event handlers
    async def broadcast(self, event):
        await self.send_json(event["payload"])
        
    async def user_online(self, event):
        """Handle user online event"""
        if hasattr(self, 'user_id') and self.user_id != event['user_id']:
            await self.send_json({
                'type': 'user_online',
                'user_id': event['user_id']
            })

    async def user_offline(self, event):
        """Handle user offline event"""
        if hasattr(self, 'user_id') and self.user_id != event['user_id']:
            await self.send_json({
                'type': 'user_offline',
                'user_id': event['user_id']
            })
            
    async def online_users_list(self, event):
        """Send list of online users to client"""
        if hasattr(self, 'user_id') and self.user_id:
            await self.send_json({
                'type': 'online_users',
                'user_ids': event['user_ids']
            })
