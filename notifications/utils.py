from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Notification

def send_notification(user, message, notification_type='info', data=None):
    """
    Create and send a real-time notification to a user.
    
    Args:
        user: The user to send the notification to
        message: The notification message
        notification_type: Type of notification (e.g., 'like', 'comment', 'follow')
        data: Additional data to include with the notification
    """
    # Create the notification in the database
    notification = Notification.objects.create(
        user=user,
        message=message,
        notification_type=notification_type,
        data=data or {}
    )
    
    # Send the notification via WebSocket
    channel_layer = get_channel_layer()
    
    # The group name should match what's used in the consumer
    group_name = f'notifications_{user.id}'
    
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            'type': 'send_notification',
            'notification': {
                'id': notification.id,
                'message': notification.message,
                'is_read': notification.is_read,
                'created_at': notification.created_at.isoformat(),
                'notification_type': notification.notification_type,
                'data': notification.data
            }
        }
    )
    
    return notification
