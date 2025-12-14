"""
Management command to test WebSocket notifications.
Usage: python manage.py test_notification <user_id> [title] [message]
Example: python manage.py test_notification 1 "Test Title" "Test message content"
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from reservation.utils import create_notification


class Command(BaseCommand):
    help = 'Send a test notification to a user via WebSocket'

    def add_arguments(self, parser):
        parser.add_argument('user_id', type=int, help='ID of the user to notify')
        parser.add_argument('--title', type=str, default='Test Notification', help='Notification title')
        parser.add_argument('--message', type=str, default='This is a test notification via WebSocket', help='Notification message')
        parser.add_argument('--type', type=str, default='test', help='Notification type')

    def handle(self, *args, **options):
        user_id = options['user_id']
        title = options['title']
        message = options['message']
        notification_type = options['type']

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User with ID {user_id} not found'))
            return

        # Create notification (which will also broadcast via WebSocket)
        notification = create_notification(
            user=user,
            notification_type=notification_type,
            title=title,
            message=message,
        )

        if notification:
            self.stdout.write(self.style.SUCCESS(f'✓ Notification sent to {user.username}'))
            self.stdout.write(f'  Title: {title}')
            self.stdout.write(f'  Message: {message}')
            self.stdout.write(f'  Type: {notification_type}')
            self.stdout.write(f'  ID: {notification.id}')
            self.stdout.write('\nNote: The notification will appear on the WebSocket-connected dashboard in real-time.')
        else:
            self.stdout.write(self.style.ERROR('Failed to create notification'))
