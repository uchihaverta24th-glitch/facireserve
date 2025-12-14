from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    path('', views.index, name="home"),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    # NOTE: don't use the path 'admin/' here because the project-level URL
    # already exposes Django's built-in admin at '/admin/'. Using the same
    # path causes the builtin admin site to be served instead of this view.
    # Use a non-conflicting path for the app's custom admin dashboard.
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('reservations/', views.reservations_list, name='reservations'),
    path('reservations/<int:reservation_id>/', views.reservation_detail, name='reservation_detail'),
    path('facilities/', views.facilities_list, name='facilities'),
    path('facilities/create/', views.admin_create_facility, name='admin_create_facility'),
    path('facilities/<int:facility_id>/', views.facility_detail, name='facility_detail'),
    path('users/', views.users_list, name='users'),
    path('users/<int:user_id>/', views.user_detail, name='user_detail'),
    path('reports/', views.reports, name='reports'),
    path('settings/', views.settings, name='settings'),
    path('activity-log/', views.activity_log, name='activity_log'),
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
    # User navigation routes (placeholders)
    path('reserve/', views.reserve_page, name='reserve_page'),
    path('equipment/', views.equipment_list, name='equipment_list'),
    path('equipment/<int:equipment_id>/', views.equipment_detail, name='equipment_detail'),
    path('equipment/<int:equipment_id>/reserve/', views.equipment_reserve, name='equipment_reserve'),
    path('equipment-reservation/<int:equipment_reservation_id>/approve/', views.admin_approve_equipment, name='admin_approve_equipment'),
    path('equipment-reservation/<int:equipment_reservation_id>/reject/', views.admin_reject_equipment, name='admin_reject_equipment'),
    path('equipment-reservation/<int:equipment_reservation_id>/clear/', views.admin_clear_equipment, name='admin_clear_equipment'),
    path('api/equipment/availability/', views.equipment_availability_api, name='equipment_availability_api'),
    path('api/facility/availability/', views.facility_availability_api, name='facility_availability_api'),
    path('api/calendar/events/', views.calendar_events_api, name='calendar_events_api'),
    path('my-reservations/', views.user_reservations, name='user_reservations'),
    path('analytics/', views.user_analytics, name='user_analytics'),
    path('profile/', views.user_profile, name='user_profile'),
    path('help/', views.user_help, name='user_help'),
    path('reservation/new/', views.new_reservation_screen, name='new_reservation'),
    path('reservation/create/', views.create_reservation, name='create_reservation'),
    path('reservation/<int:reservation_id>/approve-facility/', views.admin_approve_reservation_facility, name='admin_approve_reservation_facility'),
    path('reservation/<int:reservation_id>/reject-facility/', views.admin_reject_reservation_facility, name='admin_reject_reservation_facility'),
    path('reservation/<int:reservation_id>/cancel/', views.admin_cancel_reservation, name='admin_cancel_reservation'),
    path('facility/<int:facility_id>/soft-delete/', views.admin_soft_delete_facility_view, name='admin_soft_delete_facility'),
    path('equipment/<int:equipment_id>/soft-delete/', views.admin_soft_delete_equipment_view, name='admin_soft_delete_equipment'),
    path('notifications/', views.user_notifications, name='user_notifications'),
    path('pending/', views.user_pending_reservations, name='user_pending'),
    # Logout route (uses Django's built-in LogoutView)
    path('logout/', LogoutView.as_view(next_page='home'), name='logout'),
]
