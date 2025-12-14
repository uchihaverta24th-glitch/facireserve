"""
Activity logging utilities for tracking system actions
"""
from django.contrib.auth.models import User
from .models import ActivityLog, Notification
from django.utils import timezone
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth.models import Group
from .models import EquipmentReservation, Reservation


def log_activity(user, action, content_type, object_id, object_name, description="", ip_address=None):
    """
    Log an activity to the ActivityLog model
    
    Args:
        user: User object performing the action
        action: Action type (create, update, delete, approve, reject, view, login, logout, download, export)
        content_type: Type of content (reservation, facility, user, etc.)
        object_id: ID of the related object
        object_name: Name of the related object
        description: Optional detailed description
        ip_address: IP address of the user (optional)
    """
    try:
        ActivityLog.objects.create(
            user=user,
            action=action,
            content_type=content_type,
            object_id=object_id,
            object_name=object_name,
            description=description,
            ip_address=ip_address,
        )
    except Exception as e:
        print(f"Error logging activity: {str(e)}")


def create_notification(user, notification_type, title, message, related_object_type=None, related_object_id=None):
    """
    Create a notification for a user and send real-time WebSocket update.
    
    Args:
        user: User object to notify
        notification_type: Type of notification (reservation_created, reservation_approved, etc.)
        title: Notification title
        message: Notification message
        related_object_type: Type of related object (optional)
        related_object_id: ID of related object (optional)
    """
    try:
        # Create notification in database
        notification = Notification.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            message=message,
            related_object_type=related_object_type,
            related_object_id=related_object_id,
        )
        
        # Send real-time notification via WebSocket
        try:
            channel_layer = get_channel_layer()
            if channel_layer:
                # Get unread count for this user
                unread_count = Notification.objects.filter(
                    user=user,
                    is_read=False
                ).count()
                
                # Send to the user's notification group
                async_to_sync(channel_layer.group_send)(
                    f"notifications_user_{user.id}",
                    {
                        "type": "notification_created",
                        "notification_id": notification.id,
                        "title": title,
                        "message": message,
                        "notification_type": notification_type,
                        "unread_count": unread_count,
                    }
                )
        except Exception as e:
            # WebSocket broadcast failed, but notification still created in DB
            print(f"Warning: Failed to broadcast notification via WebSocket: {str(e)}")
        
        return notification
        
    except Exception as e:
        print(f"Error creating notification: {str(e)}")
        return None


def mark_notification_as_read(notification_id, user=None):
    """
    Mark a notification as read
    
    Args:
        notification_id: ID of the notification
        user: Optional user to verify ownership
    """
    try:
        notification = Notification.objects.get(id=notification_id)
        if user and notification.user != user:
            return False
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()
        return True
    except Notification.DoesNotExist:
        return False


def get_user_unread_notifications(user):
    """
    Get unread notifications for a user
    
    Args:
        user: User object
    
    Returns:
        QuerySet of unread notifications
    """
    return Notification.objects.filter(user=user, is_read=False).order_by('-created_at')


def get_user_unread_count(user):
    """
    Get count of unread notifications for a user
    
    Args:
        user: User object
    
    Returns:
        Count of unread notifications
    """
    return Notification.objects.filter(user=user, is_read=False).count()


def is_gso_admin(user):
    # Allow staff and superuser as global admin.
    if user.is_superuser:
        return True
    # Group check
    if user.groups.filter(name='GSO Admin').exists():
        return True
    # Strict group-only role enforcement: no profile fallback
    return False


def is_computer_center_admin(user):
    if user.is_superuser:
        return True
    if user.groups.filter(name='Computer Center Admin').exists():
        return True
    # Strict group-only role enforcement: no profile fallback
    return False


def is_facility_admin(user):
    if user.is_superuser:
        return True
    if user.groups.filter(name='Facility Admin').exists():
        return True
    # Strict group-only role enforcement: no profile fallback
    return False


def update_reservation_approval_flags(reservation: Reservation):
    """Update a reservation's approval flags based on equipment reservations.
    - If there are no gso equipment reservations, mark approved_gso=True automatically.
    - Otherwise require all gso equipment reservations to be approved.
    Same for computer_center.
    After setting flags, call check_and_finalize_approval() to confirm if all approvals are present.
    """
    # GSO
    from django.db.models import Q
    gso_qs = reservation.equipment_reservations.filter(equipment__equipment_type='gso')
    if gso_qs.exists():
        reservation.approved_gso = not gso_qs.filter(~Q(status='approved')).exists()
    else:
        reservation.approved_gso = True

    cc_qs = reservation.equipment_reservations.filter(equipment__equipment_type='computer_center')
    if cc_qs.exists():
        reservation.approved_computer_center = not cc_qs.filter(~Q(status='approved')).exists()
    else:
        reservation.approved_computer_center = True

    # Facility approvals: require all facility reservations to be approved
    fr_qs = reservation.facility_reservations.all()
    if fr_qs.exists():
        reservation.approved_facility = not fr_qs.filter(~Q(status='approved')).exists()
    else:
        # If no explicit facility reservations, fall back to previously stored flag
        reservation.approved_facility = reservation.approved_facility

    reservation.save(update_fields=['approved_gso', 'approved_computer_center', 'approved_facility'])
    reservation.check_and_finalize_approval()
