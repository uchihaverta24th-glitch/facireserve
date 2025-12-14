"""
WebSocket consumers for real-time notifications.
"""

import json
from channels.generic.websocket import AsyncWebsocketConsumer, AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from .models import Notification


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    """
    Consumer for handling real-time notifications via WebSocket.
    
    Handles:
    - User connection/disconnection to notification channel
    - Broadcasting notifications to specific user
    - Notifying unread notification count updates
    """

    async def connect(self):
        """Handle WebSocket connection."""
        self.user = self.scope["user"]
        
        # Only allow authenticated users
        if not self.user.is_authenticated:
            await self.close()
            return
        
        # Create a channel group name based on user ID
        self.group_name = f"notifications_user_{self.user.id}"
        
        # Join the group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        # Accept the WebSocket connection
        await self.accept()
        
        # Send initial unread count
        unread_count = await self.get_unread_count()
        await self.send_json({
            "type": "notification_count_update",
            "unread_count": unread_count,
        })

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        # Leave the group
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def receive_json(self, content):
        """
        Handle incoming WebSocket messages.
        
        Message types:
        - "mark_as_read": Mark a notification as read
        - "get_count": Get current unread notification count
        """
        message_type = content.get("type")
        
        if message_type == "mark_as_read":
            notification_id = content.get("notification_id")
            if notification_id:
                await self.mark_notification_read(notification_id)
                unread_count = await self.get_unread_count()
                
                # Broadcast updated count to all user's connections
                await self.channel_layer.group_send(
                    self.group_name,
                    {
                        "type": "notification_count_update",
                        "unread_count": unread_count,
                    }
                )
        
        elif message_type == "get_count":
            unread_count = await self.get_unread_count()
            await self.send_json({
                "type": "notification_count_update",
                "unread_count": unread_count,
            })

    # Handler for notifications sent via channel layer
    async def notification_created(self, event):
        """
        Handle a new notification event from the channel layer.
        Triggered by create_notification() in views/utils.
        
        Event structure:
        {
            "type": "notification_created",
            "notification_id": <id>,
            "title": "<title>",
            "message": "<message>",
            "notification_type": "<type>",
            "unread_count": <count>,
        }
        """
        # Send notification to the WebSocket
        await self.send_json({
            "type": "notification_created",
            "notification_id": event["notification_id"],
            "title": event["title"],
            "message": event["message"],
            "notification_type": event["notification_type"],
            "unread_count": event.get("unread_count", 0),
        })

    async def notification_count_update(self, event):
        """
        Handle notification count update event from the channel layer.
        """
        await self.send_json({
            "type": "notification_count_update",
            "unread_count": event["unread_count"],
        })

    @database_sync_to_async
    def get_unread_count(self):
        """Get the count of unread notifications for the current user."""
        if self.user.is_authenticated:
            return Notification.objects.filter(
                user=self.user,
                is_read=False
            ).count()
        return 0

    @database_sync_to_async
    def mark_notification_read(self, notification_id):
        """Mark a specific notification as read."""
        try:
            notification = Notification.objects.get(
                id=notification_id,
                user=self.user
            )
            notification.is_read = True
            notification.read_at = None  # Or use timezone.now() if you have read_at
            notification.save()
        except Notification.DoesNotExist:
            pass
