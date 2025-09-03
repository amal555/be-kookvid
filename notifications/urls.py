from django.urls import path
from .views import (
    NotificationListView, 
    UnreadNotificationListView,
    NotificationMarkAsReadView,
    MarkAllNotificationsReadView,
    NotificationUnreadCountView,
    TestNotificationView
)

urlpatterns = [
    # List all notifications (paginated)
    path("", NotificationListView.as_view(), name="notification-list"),
    
    # List unread notifications
    path("unread/", UnreadNotificationListView.as_view(), name="unread-notifications"),
    
    # Mark a specific notification as read
    path("<uuid:notification_id>/mark-read/", 
         NotificationMarkAsReadView.as_view(), 
         name="mark-notification-read"),
    
    # Mark all notifications as read
    path("mark-all-read/", 
         MarkAllNotificationsReadView.as_view(), 
         name="mark-all-read"),
    
    # Get unread notifications count
    path("unread-count/", 
         NotificationUnreadCountView.as_view(), 
         name="unread-count"),
    
    # Test endpoint (can be removed in production)
    path("test/", TestNotificationView.as_view(), name="test-notification"),
]