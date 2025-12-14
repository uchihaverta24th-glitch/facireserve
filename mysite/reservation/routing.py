"""
WebSocket URL routing for the reservation app.
"""

from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    # WebSocket endpoint for real-time notifications
    # Connect via: ws://localhost:8000/ws/notifications/
    re_path(r"ws/notifications/$", consumers.NotificationConsumer.as_asgi()),
]
