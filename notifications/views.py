from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView
from django.db.models import Q
from .models import Notification
from .serializers import NotificationSerializer
from .utils import send_notification

class CustomPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "limit"
    page_query_param = "page"
    max_page_size = 100

class NotificationListView(generics.ListAPIView):
    """
    Get all notifications for the authenticated user
    """
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get_queryset(self):
        return Notification.objects.filter(
            user=self.request.user
        ).order_by("-created_at")

class UnreadNotificationListView(generics.ListAPIView):
    """
    Get unread notifications for the authenticated user
    """
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Notification.objects.filter(
            user=self.request.user,
            is_read=False
        ).order_by("-created_at")

class NotificationMarkAsReadView(APIView):
    """
    Mark a specific notification as read
    """
    permission_classes = [IsAuthenticated]
    
    def patch(self, request, notification_id):
        return self.handle_mark_as_read(request, notification_id)
        
    def post(self, request, notification_id):
        return self.handle_mark_as_read(request, notification_id)
    
    def handle_mark_as_read(self, request, notification_id):
        try:
            notification = Notification.objects.get(
                id=notification_id,
                user=request.user
            )
            notification.mark_as_read()
            return Response({
                "success": True,
                "message": "Notification marked as read",
                "notification": {
                    "id": str(notification.id),
                    "is_read": notification.is_read,
                    "message": notification.message,
                    "notification_type": notification.notification_type,
                    "created_at": notification.created_at
                }
            }, status=status.HTTP_200_OK)
            
        except Notification.DoesNotExist:
            return Response({
                "success": False,
                "error": "Notification not found"
            }, status=status.HTTP_404_NOT_FOUND)

            
class MarkAllNotificationsReadView(APIView):
    """
    Mark all notifications as read for the authenticated user
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        updated = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).update(is_read=True)
        
        return Response({
            "status": "success",
            "marked_read": updated
        }, status=status.HTTP_200_OK)

class NotificationUnreadCountView(APIView):
    """
    Get the count of unread notifications
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()
        
        return Response({
            "unread_count": count
        }, status=status.HTTP_200_OK)

class TestNotificationView(APIView):
    """
    Test endpoint to send a notification to the current user
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        message = request.data.get('message', 'This is a test notification')
        notification_type = request.data.get('type', 'test')
        
        notification = send_notification(
            user=request.user,
            message=message,
            notification_type=notification_type,
            data={"test": True}
        )
        
        return Response({
            "status": "success",
            "notification_id": str(notification.id)
        }, status=status.HTTP_201_CREATED)

    def get(self, request):
        count = Notification.objects.filter(
            recipient=request.user.profile, is_read=False
        ).count()
        return Response({"count": count})
