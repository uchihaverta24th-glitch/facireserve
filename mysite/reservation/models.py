from django.db import models
from django.contrib.auth.models import User

class FacilityType(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Facility(models.Model):
    name = models.CharField(max_length=150)
    type = models.ForeignKey(FacilityType, on_delete=models.CASCADE)
    description = models.TextField()
    image = models.ImageField(upload_to="facilities/")
    capacity = models.IntegerField(default=50)
    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Event(models.Model):
    title = models.CharField(max_length=150)
    date = models.DateField()
    description = models.TextField()
    image = models.ImageField(upload_to="events/")

    def __str__(self):
        return self.title


class Slider(models.Model):
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=200)
    image = models.ImageField(upload_to="slider/")
    button_text = models.CharField(max_length=50, default="Explore")
    button_link = models.CharField(max_length=200, default="#")

    def __str__(self):
        return self.title


class Reservation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('in_progress', 'In Progress'),
        ('needs_post_check', 'Needs Post-Check'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reservations')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Approvals from independent authorities
    approved_facility = models.BooleanField(default=False)
    approved_gso = models.BooleanField(default=False)
    approved_computer_center = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        facs = ', '.join([f.name for f in self.facilities.all()])
        return f"{facs} - {self.user.username} ({self.start_time.strftime('%Y-%m-%d')})"

    def check_and_finalize_approval(self):
        """If all required approvers have approved, set status to 'confirmed'."""
        if self.approved_facility and self.approved_gso and self.approved_computer_center:
            self.status = 'confirmed'
            self.save()

    # Many-to-many to Facility via through model for multi-facility reservations
    facilities = models.ManyToManyField('Facility', through='FacilityReservation', related_name='facility_reservations')


class ActivityLog(models.Model):
    ACTION_CHOICES = [
        ('create', 'Created'),
        ('update', 'Updated'),
        ('delete', 'Deleted'),
        ('approve', 'Approved'),
        ('reject', 'Rejected'),
        ('view', 'Viewed'),
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('download', 'Downloaded'),
        ('export', 'Exported'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='activity_logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    content_type = models.CharField(max_length=50)  # 'reservation', 'facility', 'user', etc.
    object_id = models.IntegerField(null=True, blank=True)
    object_name = models.CharField(max_length=255)  # Name of the object for logging
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['action', '-timestamp']),
            models.Index(fields=['content_type', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.get_action_display()} {self.content_type} at {self.timestamp.strftime('%Y-%m-%d %H:%M')}"


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('reservation_created', 'Reservation Created'),
        ('reservation_approved', 'Reservation Approved'),
        ('reservation_rejected', 'Reservation Rejected'),
        ('facility_updated', 'Facility Updated'),
        ('user_activity', 'User Activity'),
        ('system_alert', 'System Alert'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    related_object_type = models.CharField(max_length=50, blank=True)  # 'reservation', 'facility', etc.
    related_object_id = models.IntegerField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'is_read']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"


class Equipment(models.Model):
    EQUIPMENT_TYPES = [
        ('gso', 'GSO Equipment'),
        ('computer_center', 'Computer Center Equipment'),
    ]

    name = models.CharField(max_length=150)
    equipment_type = models.CharField(max_length=50, choices=EQUIPMENT_TYPES)
    description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=1)
    image = models.ImageField(upload_to="equipment/", null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.get_equipment_type_display()} — {self.name}"

    def available_quantity(self, start_time, end_time, exclude_reservation_id=None):
        """
        Calculate available quantity for the equipment in the given time range.
        Only approved equipment reservations block availability (per requirements).
        """
        from django.db.models import Sum, Q

        qs = EquipmentReservation.objects.filter(
            equipment=self,
            status='approved',
            reservation__start_time__lt=end_time,
            reservation__end_time__gt=start_time,
        )
        if exclude_reservation_id:
            qs = qs.exclude(reservation__id=exclude_reservation_id)

        reserved = qs.aggregate(total=Sum('quantity'))['total'] or 0
        available = max(self.quantity - reserved, 0)
        return available


    def is_fully_booked(self, start_time, end_time):
        return self.available_quantity(start_time, end_time) <= 0


class EquipmentReservation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ]

    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='reservations')
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='equipment_reservations')
    quantity = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    damage_report = models.TextField(blank=True, null=True)
    post_event_cleared = models.BooleanField(default=False)
    cleared_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='cleared_equipment_reservations')
    cleared_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
            return f"{self.equipment.name} x{self.quantity} for {self.reservation}" 

    def is_blocking(self):
        return self.status == 'approved'


class FacilityReservation(models.Model):
    """Through model linking Reservation to Facility for multi-facility reservations."""
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='facility_reservations')
    facility = models.ForeignKey(Facility, on_delete=models.CASCADE, related_name='facility_reservation_links')
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.reservation.id} ↔ {self.facility.name} ({self.status})"
