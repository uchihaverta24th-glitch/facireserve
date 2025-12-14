from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import Facility, Event, Slider, FacilityType, Reservation, ActivityLog, Notification, Equipment, EquipmentReservation


@admin.register(FacilityType)
class FacilityTypeAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'capacity', 'image_preview', 'description')
    search_fields = ('name', 'type__name')
    list_filter = ('type',)
    # managers M2M removed; role/Group-based RBAC controls access in admin dashboard views

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:60px; object-fit:cover;" />', obj.image.url)
        return '-'

    image_preview.short_description = 'Image'
    # Admin soft-delete and action helpers moved to custom admin views and dashboard UI


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'date', 'image_preview', 'description')
    search_fields = ('title',)
    list_filter = ('date',)
    ordering = ('-date',)

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:60px; object-fit:cover;" />', obj.image.url)
        return '-'

    image_preview.short_description = 'Image'


@admin.register(Slider)
class SliderAdmin(admin.ModelAdmin):
    list_display = ('title', 'subtitle', 'button_text', 'image_preview')
    search_fields = ('title', 'subtitle')

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:60px; object-fit:cover;" />', obj.image.url)
        return '-'

    image_preview.short_description = 'Image'


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    def facilities_list(self, obj):
        return ', '.join([f.name for f in obj.facilities.all()])
    facilities_list.short_description = 'Facilities'

    list_display = ('facilities_list', 'user', 'start_time', 'end_time', 'status', 'created_at')
    search_fields = ('facilities__name', 'user__username', 'user__email')
    list_filter = ('status', 'created_at')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')

    # Reservation-level approvals are handled via the custom admin dashboard views


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'content_type', 'object_name', 'timestamp')
    search_fields = ('user__username', 'object_name', 'description')
    list_filter = ('action', 'content_type', 'timestamp')
    readonly_fields = ('timestamp', 'user', 'action', 'content_type', 'object_id', 'object_name', 'ip_address')
    ordering = ('-timestamp',)
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'notification_type', 'is_read', 'created_at')
    search_fields = ('user__username', 'title', 'message')
    list_filter = ('notification_type', 'is_read', 'created_at')
    readonly_fields = ('created_at', 'read_at')
    ordering = ('-created_at',)


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'equipment_type', 'quantity', 'is_active', 'is_deleted')
    list_filter = ('equipment_type', 'is_active')
    search_fields = ('name', 'description')
    # managed_by M2M removed; role/Group-based RBAC controls access in admin dashboard views
    # Equipment soft-delete moved to custom admin dashboard views


@admin.register(EquipmentReservation)
class EquipmentReservationAdmin(admin.ModelAdmin):
    list_display = ('equipment', 'reservation', 'quantity', 'status', 'created_at')
    list_filter = ('status', 'equipment__equipment_type')
    search_fields = ('equipment__name', 'reservation__user__username')
    readonly_fields = ('created_at', 'updated_at')
    # Equipment reservation approval and post-event clearance moved to custom admin views
