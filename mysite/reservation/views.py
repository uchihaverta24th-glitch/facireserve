from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import Http404
from django.utils import timezone
from datetime import timedelta, date
from django.db.models import Count, Q
from .models import Facility, Event, Slider, FacilityType, Reservation, ActivityLog, Notification, FacilityReservation
from .models import Equipment, EquipmentReservation
from .utils import log_activity, create_notification
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.http import JsonResponse
from django.utils.dateparse import parse_datetime

def index(request):
    sliders = Slider.objects.all()
    facilities = Facility.objects.filter(is_active=True, is_deleted=False)[:6]
    events = Event.objects.all()[:3]
    facility_types = FacilityType.objects.all()

    context = {
        'sliders': sliders,
        'facilities': facilities,
        'events': events,
        'facility_types': facility_types,
    }

    return render(request, "reservation/index.html", context)


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            # Log the login activity
            log_activity(
                user=user,
                action='login',
                content_type='user',
                object_id=user.id,
                object_name=user.username,
                description=f"User logged in",
            )
            messages.success(request, 'Login successful!')
            # Redirect admin users to admin dashboard, others to home
            if user.is_staff:
                return redirect('admin_dashboard')
            # Redirect regular users to the user dashboard
            return redirect('user_dashboard')
        else:
            messages.error(request, 'Invalid credentials')
            return redirect('home')
    return redirect('home')


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_dashboard(request):
    """Admin dashboard view - restricted to staff users - with real DB data"""
    from django.utils import timezone
    from datetime import timedelta
    from django.db.models import Count, Q
    
    # Get statistics, filtered by admin role and ownership
    from .utils import is_facility_admin, is_gso_admin, is_computer_center_admin
    is_fac_admin = is_facility_admin(request.user)
    is_gso_admin_flag = is_gso_admin(request.user)
    is_cc_admin = is_computer_center_admin(request.user)

    # IDs for manager-owned items to help the template hide unauthorized actions
    # For role-based management, we don't have per-object managers. Role membership grants authority.
    managed_facility_ids = []
    managed_equipment_ids = []

    # Equipment list shown in admin dashboard filtered by role
    if is_gso_admin_flag and not request.user.is_superuser:
        equipment_list_qs = Equipment.objects.filter(is_active=True, is_deleted=False, equipment_type='gso')
    elif is_cc_admin and not request.user.is_superuser:
        equipment_list_qs = Equipment.objects.filter(is_active=True, is_deleted=False, equipment_type='computer_center')
    else:
        equipment_list_qs = Equipment.objects.filter(is_active=True, is_deleted=False)

    if is_fac_admin and not request.user.is_superuser:
        total_facilities = Facility.objects.filter(is_deleted=False).count()
    else:
        total_facilities = Facility.objects.filter(is_deleted=False).count()
    total_users = User.objects.count()
    # Reservations filtered by admin role
    if is_fac_admin and not request.user.is_superuser:
        total_reservations = Reservation.objects.count()
    elif is_gso_admin_flag and not request.user.is_superuser:
        total_reservations = Reservation.objects.filter(equipment_reservations__equipment__equipment_type='gso').distinct().count()
    elif is_cc_admin and not request.user.is_superuser:
        total_reservations = Reservation.objects.filter(equipment_reservations__equipment__equipment_type='computer_center').distinct().count()
    else:
        total_reservations = Reservation.objects.count()
    
    # Reservations by status
    pending_count = Reservation.objects.filter(status='pending').count()
    confirmed_count = Reservation.objects.filter(status='confirmed').count()
    cancelled_count = Reservation.objects.filter(status='cancelled').count()
    completed_count = Reservation.objects.filter(status='completed').count()
    
    # Recent reservations (last 5)
    # Recent reservations filtered by role
    recent_qs = Reservation.objects.select_related('user').prefetch_related('facilities').order_by('-created_at')
    if is_fac_admin and not request.user.is_superuser:
        # Facility admins see all facility reservations
        pass
    if is_gso_admin_flag and not request.user.is_superuser:
        recent_qs = recent_qs.filter(equipment_reservations__equipment__equipment_type='gso')
    if is_cc_admin and not request.user.is_superuser:
        recent_qs = recent_qs.filter(equipment_reservations__equipment__equipment_type='computer_center')
    recent_reservations = recent_qs.distinct()[:5]
    
    # Reservations by facility (top 5)
    if is_fac_admin and not request.user.is_superuser:
        facility_usage = Facility.objects.filter(is_deleted=False).annotate(
            reservation_count=Count('facility_reservations')
        ).order_by('-reservation_count')[:5]
    else:
        facility_usage = Facility.objects.filter(is_deleted=False).annotate(
        reservation_count=Count('facility_reservations')
    ).order_by('-reservation_count')[:5]
    
    # Monthly reservation data (last 12 months for charts)
    now = timezone.now()
    monthly_data = []
    monthly_labels = []
    
    for i in range(11, -1, -1):
        month_start = now.replace(day=1) - timedelta(days=30*i)
        month_start = month_start.replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        reservations_count = Reservation.objects.filter(
            created_at__gte=month_start,
            created_at__lte=month_end
        ).count()
        
        cancellations_count = Reservation.objects.filter(
            created_at__gte=month_start,
            created_at__lte=month_end,
            status='cancelled'
        ).count()
        
        monthly_data.append({
            'month': month_start.strftime('%b'),
            'reservations': reservations_count,
            'cancellations': cancellations_count
        })
        monthly_labels.append(month_start.strftime('%b'))
    
    # Facility type breakdown
    facility_types = FacilityType.objects.annotate(
        count=Count('facility')
    ).order_by('-count')
    
    facility_type_labels = [ft.name for ft in facility_types]
    facility_type_counts = [ft.count for ft in facility_types]
    
    context = {
        'admin_user': request.user,
        'total_facilities': total_facilities,
        'total_users': total_users,
        'total_reservations': total_reservations,
        'pending_count': pending_count,
        'confirmed_count': confirmed_count,
        'cancelled_count': cancelled_count,
        'completed_count': completed_count,
        'recent_reservations': recent_reservations,
        'facility_usage': facility_usage,
        'equipment_list': equipment_list_qs[:10],
        # Pending equipment reservations for quick approval/clear actions in dashboard
        'pending_equipment_reservations': EquipmentReservation.objects.filter(status='pending').filter(
            equipment__equipment_type='gso' if is_gso_admin_flag else 'computer_center' if is_cc_admin else None
        )[:10] if (is_gso_admin_flag or is_cc_admin) else EquipmentReservation.objects.filter(status='pending')[:10],
        'pending_clear_equipment': EquipmentReservation.objects.filter(status='approved', post_event_cleared=False).filter(equipment__equipment_type='gso' if is_gso_admin_flag else 'computer_center' if is_cc_admin else None)[:10] if (is_gso_admin_flag or is_cc_admin) else [],
        'monthly_data': monthly_data,
        'monthly_labels': monthly_labels,
        'facility_type_labels': facility_type_labels,
        'facility_type_counts': facility_type_counts,
        'is_fac_admin': is_fac_admin,
        'is_gso_admin': is_gso_admin_flag,
        'is_cc_admin': is_cc_admin,
    }
    return render(request, "reservation/admin_dashboard.html", context)


@login_required
def user_dashboard(request):
    """User dashboard for regular users (students, faculty, staff)."""
    user = request.user
    now = timezone.now()

    # Helper: pretty duration string for reservations
    def _duration_text(reservation):
        # If same day, show time range. Otherwise show date range.
        start = timezone.localtime(reservation.start_time)
        end = timezone.localtime(reservation.end_time)
        if start.date() == end.date():
            return f"{start.strftime('%b %d, %Y %I:%M %p')} — {end.strftime('%I:%M %p')}"
        return f"{start.strftime('%b %d %I:%M %p')} — {end.strftime('%b %d %I:%M %p')}"

    # 1) Upcoming Reservations (next 30 days)
    upcoming_window_end = now + timedelta(days=30)
    upcoming_qs = Reservation.objects.select_related('user').prefetch_related('facilities').filter(
        user=user,
        start_time__gte=now,
        start_time__lte=upcoming_window_end
    ).exclude(status__in=['cancelled', 'rejected']).order_by('start_time')

    upcoming_reservations = list(upcoming_qs)
    for r in upcoming_reservations:
        # attach helper attribute for template
        r.duration_text = _duration_text(r)

    upcoming_count = len(upcoming_reservations)

    # 2) Active Today (reservations that occur today and are confirmed or ongoing)
    today_start = timezone.make_aware(timezone.datetime.combine(date.today(), timezone.datetime.min.time()))
    today_end = timezone.make_aware(timezone.datetime.combine(date.today(), timezone.datetime.max.time()))

    active_today_qs = Reservation.objects.select_related('user').prefetch_related('facilities').filter(
        user=user,
        start_time__lte=today_end,
        end_time__gte=today_start,
    ).filter(
        Q(status='confirmed') | Q(start_time__lte=now, end_time__gte=now)
    ).order_by('start_time')

    # Count unique reservations active today
    active_today = active_today_qs.count()

    # 3) Pending Approvals
    pending_count = Reservation.objects.filter(user=user, status='pending').count()

    # 4) Announcements (if model exists)
    try:
        from .models import Announcement  # type: ignore
        announcements = Announcement.objects.filter(published=True).order_by('-published_at')[:5]
    except Exception:
        # Announcement model may not exist; fall back to Event as an announcement-like model
        try:
            announcements = Event.objects.order_by('-date')[:5]
        except Exception:
            announcements = []

    # 5) Facility Availability (no confirmed reservation overlapping now)
    # We annotate each Facility with the count of conflicting confirmed reservations at 'now'
    available_facilities = Facility.objects.filter(is_active=True, is_deleted=False).annotate(
        conflicts=Count('facility_reservation_links', filter=Q(facility_reservation_links__reservation__status='confirmed', facility_reservation_links__reservation__start_time__lte=now, facility_reservation_links__reservation__end_time__gte=now))
    ).filter(conflicts=0).order_by('name')[:5]

    # 6) Notifications for user
    notifications = Notification.objects.filter(user=user).order_by('-created_at')[:10]

    context = {
        'upcoming_reservations': upcoming_reservations,
        'upcoming_count': upcoming_count,
        'active_today': active_today,
        'pending_count': pending_count,
        'available_facilities': available_facilities,
        'notifications': notifications,
        'announcements': announcements,
    }

    return render(request, 'reservation/user_dashboard.html', context)


def signup_view(request):
    if request.method == 'POST':
        first = request.POST.get('firstname', '').strip()
        middle = request.POST.get('display_name', '').strip()
        last = request.POST.get('lastname', '').strip()
        pw1 = request.POST.get('password1')
        pw2 = request.POST.get('password2')
        department = request.POST.get('department', 'college')
        role = request.POST.get('role', 'student')
        id_number = request.POST.get('id_number', '').strip()

        if not first or not last:
            messages.error(request, 'Firstname and lastname are required.')
            return redirect('home')

        if pw1 != pw2 or not pw1:
            messages.error(request, 'Passwords do not match or are empty.')
            return redirect('home')

        # construct email/username
        username = f"{first.lower()}.{last.lower()}@holychild.edu.ph"

        if User.objects.filter(username=username).exists() or User.objects.filter(email=username).exists():
            messages.error(request, 'An account with this school email already exists.')
            return redirect('home')

        user = User.objects.create_user(username=username, email=username, first_name=first, last_name=last)
        user.set_password(pw1)
        user.save()

        # attach profile fields if Profile exists
        try:
            profile = user.profile
            profile.middle_name = middle
            profile.department = department
            profile.role = role
            profile.id_number = id_number
            profile.save()
        except AttributeError:
            # Profile model not found, skip profile setup
            pass

        messages.success(request, 'Account created. You can now log in using your school email.')
        return redirect('home')

    return redirect('home')


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def reservations_list(request):
    """Admin reservations management page"""
    from django.db.models import Q
    
    # Get filter parameters from query string
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    
    # Start with all reservations, ordered by newest first, then narrow by role
    from .utils import is_facility_admin, is_gso_admin, is_computer_center_admin
    is_fac_admin = is_facility_admin(request.user)
    is_gso_admin_flag = is_gso_admin(request.user)
    is_cc_admin = is_computer_center_admin(request.user)

    reservations = Reservation.objects.select_related('facility', 'user').order_by('-created_at')
    if is_fac_admin and not request.user.is_superuser:
        # Facility admins see all reservations
        pass
    elif is_gso_admin_flag and not request.user.is_superuser:
        reservations = reservations.filter(equipment_reservations__equipment__equipment_type='gso')
    elif is_cc_admin and not request.user.is_superuser:
        reservations = reservations.filter(equipment_reservations__equipment__equipment_type='computer_center')
    
    # Apply status filter
    if status_filter:
        reservations = reservations.filter(status=status_filter)
    
    # Apply search filter (search in facility name, user name, user email)
    if search_query:
        reservations = reservations.filter(
            Q(facility__name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query)
        )
    
    # Get status counts for filter buttons
    status_counts = {
        'pending': Reservation.objects.filter(status='pending').count(),
        'confirmed': Reservation.objects.filter(status='confirmed').count(),
        'cancelled': Reservation.objects.filter(status='cancelled').count(),
        'completed': Reservation.objects.filter(status='completed').count(),
    }
    
    context = {
        'reservations': reservations,
        'status_filter': status_filter,
        'search_query': search_query,
        'status_counts': status_counts,
    }
    return render(request, 'reservation/reservations_list.html', context)


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def reservation_detail(request, reservation_id):
    """View and manage individual reservation"""
    try:
        reservation = Reservation.objects.select_related('user').prefetch_related('facilities').get(id=reservation_id)
    except Reservation.DoesNotExist:
        raise Http404('Reservation not found')
    # View-level access: restrict staff users to their managed domains only
    if request.user.is_staff and not request.user.is_superuser:
        from .utils import is_facility_admin, is_gso_admin, is_computer_center_admin
        allowed = False
        if is_facility_admin(request.user):
            allowed = True
        # Equipment managers are allowed if any equipment in the reservation is managed by the admin
        if is_gso_admin(request.user) and reservation.equipment_reservations.filter(equipment__equipment_type='gso').exists():
            allowed = True
        if is_computer_center_admin(request.user) and reservation.equipment_reservations.filter(equipment__equipment_type='computer_center').exists():
            allowed = True
        if not allowed:
            return HttpResponse(status=403)
    
    # Handle status update (approve/reject/cancel)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        from .utils import is_facility_admin
        # Only allow staff that manages the facility or superuser to set reservation status
        if not (request.user.is_superuser or is_facility_admin(request.user)):
            return HttpResponse(status=403)
        if new_status in dict(Reservation.STATUS_CHOICES):
            old_status = reservation.status
            if new_status == 'confirmed':
                reservation.status = 'confirmed'
            elif new_status == 'rejected':
                reservation.status = 'rejected'
            elif new_status == 'cancelled':
                reservation.status = 'cancelled'
            reservation.save()
            
            # Log the activity (include facility names)
            fac_names = ', '.join([f.name for f in reservation.facilities.all()])
            log_activity(
                user=request.user,
                action='update',
                content_type='reservation',
                object_id=reservation.id,
                object_name=f"{fac_names} - {reservation.user.username}",
                description=f"Status changed from {old_status} to {new_status}",
            )
            
            # Create notification for the reservation user
            fac_list = ', '.join([f.name for f in reservation.facilities.all()])
            create_notification(
                user=reservation.user,
                notification_type='reservation_approved' if new_status == 'confirmed' else 'reservation_rejected' if new_status == 'cancelled' else 'user_activity',
                title=f"Reservation {new_status.capitalize()}",
                message=f"Your reservation for {fac_list} has been {new_status}.",
                related_object_type='reservation',
                related_object_id=reservation.id,
            )
            
            messages.success(request, f'Reservation status updated to {reservation.get_status_display()}.')
            return redirect('reservations')
    
    from .utils import is_facility_admin, is_gso_admin, is_computer_center_admin
    can_manage = False
    if request.user.is_superuser:
        can_manage = True
    if is_facility_admin(request.user):
        can_manage = True
    if is_gso_admin(request.user) and reservation.equipment_reservations.filter(equipment__equipment_type='gso').exists():
        can_manage = True
    if is_computer_center_admin(request.user) and reservation.equipment_reservations.filter(equipment__equipment_type='computer_center').exists():
        can_manage = True
    context = {
        'reservation': reservation,
        'status_choices': Reservation.STATUS_CHOICES,
        'can_manage': can_manage,
    }
    return render(request, 'reservation/reservation_detail.html', context)


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def facilities_list(request):
    """List and filter all facilities"""
    from django.db.models import Count, Q
    
    type_filter = request.GET.get('type', '')
    search_query = request.GET.get('search', '')
    
    # Start with all facilities, ordered by name
    from .utils import is_facility_admin
    is_fac_admin = is_facility_admin(request.user)
    if is_fac_admin and not request.user.is_superuser:
        facilities = Facility.objects.select_related('type').filter(is_deleted=False).annotate(
            reservation_count=Count('facility_reservations')
        ).order_by('name')
    else:
        facilities = Facility.objects.select_related('type').filter(is_deleted=False).annotate(
            reservation_count=Count('facility_reservations')
        ).order_by('name')
    
    # Apply type filter
    if type_filter:
        facilities = facilities.filter(type__id=type_filter)
    
    # Apply search filter (search in facility name and description)
    if search_query:
        facilities = facilities.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Get facility type counts for filter buttons
    facility_types = FacilityType.objects.annotate(
        facility_count=Count('facility')
    ).order_by('name')
    
    from .utils import is_facility_admin
    is_fac_admin = is_facility_admin(request.user)

    context = {
        'facilities': facilities,
        'facility_types': facility_types,
        'type_filter': type_filter,
        'search_query': search_query,
        'is_fac_admin': is_fac_admin,
    }
    return render(request, 'reservation/facilities_list.html', context)


@login_required(login_url='home')
def admin_create_facility(request):
    """AJAX endpoint to create a new Facility from Admin Dashboard.
    Restricted to Facility Admins and superusers. Returns JSON.
    """
    from .utils import is_facility_admin
    # require staff
    if not request.user.is_staff:
        return JsonResponse({'error': 'forbidden', 'message': 'You are not authorized.'}, status=403)
    if not request.user.is_superuser and not is_facility_admin(request.user):
        return JsonResponse({'error': 'forbidden', 'message': 'You are not authorized to create facilities.'}, status=403)

    if request.method != 'POST':
        return JsonResponse({'error': 'method', 'message': 'POST required.'}, status=405)

    # Read POST data and FILES
    name = request.POST.get('name', '').strip()
    description = request.POST.get('description', '').strip()
    capacity = request.POST.get('capacity', '')
    type_id = request.POST.get('type')
    is_active = request.POST.get('is_active', 'on') in ['on', 'true', '1']
    image = request.FILES.get('image')

    # Validate required
    errors = []
    if not name:
        errors.append('Name is required')
    if not description:
        errors.append('Description is required')
    try:
        capacity_val = int(capacity)
        if capacity_val <= 0:
            errors.append('Capacity must be a positive integer')
    except Exception:
        errors.append('Capacity must be a positive integer')

    from .models import FacilityType
    try:
        ftype = FacilityType.objects.get(id=type_id) if type_id else None
    except FacilityType.DoesNotExist:
        ftype = None
    if not ftype:
        errors.append('Facility type is required')

    # Image is required per model (not blank), ensure provided
    if not image:
        errors.append('Image is required')

    if errors:
        return JsonResponse({'error': 'validation', 'message': '; '.join(errors)}, status=400)

    # Create facility
    facility = Facility.objects.create(
        name=name,
        description=description,
        capacity=capacity_val,
        type=ftype,
        image=image,
        is_active=is_active,
        is_deleted=False,
    )

    # Log activity
    try:
        log_activity(user=request.user, action='create', content_type='facility', object_id=facility.id, object_name=facility.name, description='Created via admin dashboard')
    except Exception:
        pass

    return JsonResponse({'ok': True, 'facility': {'id': facility.id, 'name': facility.name, 'capacity': facility.capacity}})


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def facility_detail(request, facility_id):
    """View and manage individual facility"""
    try:
        facility = Facility.objects.select_related('type').filter(is_deleted=False).annotate(
            reservation_count=Count('facility_reservations')
        ).get(id=facility_id)
    except Facility.DoesNotExist:
        raise Http404('Facility not found')
    from .utils import is_facility_admin
    if request.user.is_staff and not request.user.is_superuser and is_facility_admin(request.user):
        # Ensure this admin manages this facility
        # Facility admins can manage facilities based on role membership; no per-object ownership enforced
            return HttpResponse(status=403)
    
    # Handle facility update (name, description, capacity, type)
    if request.method == 'POST':
        facility.name = request.POST.get('name', facility.name)
        facility.description = request.POST.get('description', facility.description)
        facility.capacity = request.POST.get('capacity', facility.capacity)
        facility_type_id = request.POST.get('type')
        if facility_type_id:
            facility.type_id = facility_type_id
        facility.save()
        messages.success(request, f'Facility "{facility.name}" updated successfully.')
        return redirect('facilities')
    
    # Get recent reservations for this facility (via the through model)
    recent_reservations = Reservation.objects.filter(facilities=facility).select_related('user').order_by('-created_at')[:5]
    
    context = {
        'facility': facility,
        'facility_types': FacilityType.objects.all().order_by('name'),
        'recent_reservations': recent_reservations,
    }
    return render(request, 'reservation/facility_detail.html', context)


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def users_list(request):
    """List and filter all users"""
    from django.db.models import Count, Q
    
    role_filter = request.GET.get('role', '')
    search_query = request.GET.get('search', '')
    
    # Start with all users, ordered by date joined (newest first)
    users = User.objects.annotate(
        reservation_count=Count('reservations')
    ).order_by('-date_joined')
    
    # Apply role filter
    if role_filter == 'staff':
        users = users.filter(is_staff=True)
    elif role_filter == 'regular':
        users = users.filter(is_staff=False)
    
    # Apply search filter (search in username, email, first name, last name)
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    # Get role counts
    staff_count = User.objects.filter(is_staff=True).count()
    regular_count = User.objects.filter(is_staff=False).count()
    
    context = {
        'users': users,
        'staff_count': staff_count,
        'regular_count': regular_count,
        'role_filter': role_filter,
        'search_query': search_query,
    }
    return render(request, 'reservation/users_list.html', context)


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def user_detail(request, user_id):
    """View and manage individual user"""
    try:
        user = User.objects.annotate(
            reservation_count=Count('reservations')
        ).get(id=user_id)
    except User.DoesNotExist:
        raise Http404('User not found')
    
    # Handle user update (first name, last name, email, is_staff)
    if request.method == 'POST':
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        is_staff = request.POST.get('is_staff')
        user.is_staff = is_staff == 'on'
        user.save()
        messages.success(request, f'User "{user.get_full_name() or user.username}" updated successfully.')
        return redirect('users')
    
    # Get user's reservations (prefetch facilities for display)
    user_reservations = user.reservations.prefetch_related('facilities').order_by('-created_at')[:5]
    
    # Get reservation status breakdown
    reservation_stats = {
        'pending': user.reservations.filter(status='pending').count(),
        'confirmed': user.reservations.filter(status='confirmed').count(),
        'cancelled': user.reservations.filter(status='cancelled').count(),
        'completed': user.reservations.filter(status='completed').count(),
    }
    
    context = {
        'user': user,
        'user_reservations': user_reservations,
        'reservation_stats': reservation_stats,
    }
    return render(request, 'reservation/user_detail.html', context)


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def reports(request):
    """Reports and analytics page"""
    from django.db.models import Count, Q
    from django.utils import timezone
    from datetime import timedelta
    
    # Get date range filter
    days_filter = request.GET.get('days', '30')
    try:
        days = int(days_filter)
    except (ValueError, TypeError):
        days = 30
    
    start_date = timezone.now() - timedelta(days=days)
    
    # Reservation statistics
    total_reservations = Reservation.objects.count()
    reservations_in_period = Reservation.objects.filter(created_at__gte=start_date)
    
    reservation_status_breakdown = {
        'pending': Reservation.objects.filter(status='pending').count(),
        'confirmed': Reservation.objects.filter(status='confirmed').count(),
        'completed': Reservation.objects.filter(status='completed').count(),
        'cancelled': Reservation.objects.filter(status='cancelled').count(),
    }
    
    # Facility statistics
    total_facilities = Facility.objects.filter(is_deleted=False).count()
    facility_usage = Facility.objects.filter(is_deleted=False).annotate(
        reservation_count=Count('facility_reservations')
    ).order_by('-reservation_count')[:10]
    
    # User statistics
    total_users = User.objects.count()
    staff_users = User.objects.filter(is_staff=True).count()
    active_users = User.objects.filter(
        last_login__gte=start_date
    ).count()
    
    # Activity statistics
    total_activities = ActivityLog.objects.count()
    activities_in_period = ActivityLog.objects.filter(
        timestamp__gte=start_date
    ).values('action').annotate(count=Count('action')).order_by('-count')
    
    # Reservation trend data
    from datetime import date
    reservation_trend = []
    for i in range(days, 0, -1):
        day = timezone.now().date() - timedelta(days=i)
        count = Reservation.objects.filter(
            created_at__date=day
        ).count()
        reservation_trend.append({
            'date': day.strftime('%m/%d'),
            'count': count,
        })
    
    context = {
        'total_reservations': total_reservations,
        'reservations_in_period': reservations_in_period.count(),
        'reservation_status_breakdown': reservation_status_breakdown,
        'total_facilities': total_facilities,
        'facility_usage': facility_usage,
        'total_users': total_users,
        'staff_users': staff_users,
        'active_users': active_users,
        'total_activities': total_activities,
        'activities_in_period': activities_in_period,
        'reservation_trend': reservation_trend,
        'days_filter': days_filter,
    }
    return render(request, 'reservation/reports.html', context)


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def settings(request):
    """Admin settings page"""
    if request.method == 'POST':
        admin_user = request.user
        # Handle password change separately
        if request.POST.get('action') == 'change_password':
            current_password = request.POST.get('current_password')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')

            # Validate current password
            if not admin_user.check_password(current_password):
                messages.error(request, 'Current password is incorrect.')
                return redirect('settings')

            # Basic new password checks
            if not new_password or len(new_password) < 8:
                messages.error(request, 'New password must be at least 8 characters long.')
                return redirect('settings')

            if new_password != confirm_password:
                messages.error(request, 'New password and confirmation do not match.')
                return redirect('settings')

            # Use Django's set_password to securely update the password hash
            admin_user.set_password(new_password)
            admin_user.save()

            # Ensure the session remains valid for the current user
            try:
                update_session_auth_hash(request, admin_user)
            except Exception:
                # If session update fails, force logout and require re-login
                messages.warning(request, 'Password changed. Please log in again.')
                return redirect('login')

            # Log the password change activity
            try:
                log_activity(
                    user=admin_user,
                    action='update',
                    content_type='user',
                    object_id=admin_user.id,
                    object_name=admin_user.username,
                    description='Administrator changed their password.'
                )
            except Exception:
                pass

            messages.success(request, 'Password changed successfully.')
            return redirect('settings')

        # Otherwise update other admin user settings
        admin_user.first_name = request.POST.get('first_name', admin_user.first_name)
        admin_user.last_name = request.POST.get('last_name', admin_user.last_name)
        admin_user.email = request.POST.get('email', admin_user.email)
        admin_user.save()
        messages.success(request, 'Settings updated successfully.')
        return redirect('settings')
    
    context = {
        'admin_user': request.user,
    }
    return render(request, 'reservation/settings.html', context)


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def activity_log(request):
    """View activity logs with filtering"""
    from django.db.models import Q
    
    action_filter = request.GET.get('action', '')
    user_filter = request.GET.get('user', '')
    search_query = request.GET.get('search', '')
    
    # Start with all activity logs, ordered by newest first
    activities = ActivityLog.objects.select_related('user').order_by('-timestamp')
    
    # Apply action filter
    if action_filter:
        activities = activities.filter(action=action_filter)
    
    # Apply user filter
    if user_filter:
        activities = activities.filter(user__id=user_filter)
    
    # Apply search filter
    if search_query:
        activities = activities.filter(
            Q(object_name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(user__username__icontains=search_query)
        )
    
    # Get unique actions and users for filters
    action_choices = ActivityLog.ACTION_CHOICES
    users_with_activity = User.objects.filter(
        activity_logs__isnull=False
    ).distinct().order_by('username')
    
    context = {
        'activities': activities[:1000],  # Limit to 1000 most recent
        'action_filter': action_filter,
        'user_filter': user_filter,
        'search_query': search_query,
        'action_choices': action_choices,
        'users_with_activity': users_with_activity,
    }
    return render(request, 'reservation/activity_log.html', context)


# --- Placeholder user pages for navigation (requirements: login + render template + context) ---
@login_required
def reserve_page(request):
    """Reserve landing page placeholder"""
    context = {}
    return render(request, 'reservation/reserve_page.html', context)


def equipment_list(request):
    """List all equipment (active and available on user-facing pages)."""
    from .utils import is_gso_admin, is_computer_center_admin
    is_gso_admin_flag = is_gso_admin(request.user) if request.user.is_authenticated else False
    is_cc_admin = is_computer_center_admin(request.user) if request.user.is_authenticated else False
    # If staff and admin in specific domain, limit equipment shown to their managed equipment only
    if request.user.is_authenticated and request.user.is_staff and not request.user.is_superuser:
        if is_gso_admin_flag:
            equipment_qs = Equipment.objects.filter(is_active=True, is_deleted=False, equipment_type='gso')
        elif is_cc_admin:
            equipment_qs = Equipment.objects.filter(is_active=True, is_deleted=False, equipment_type='computer_center')
        else:
            equipment_qs = Equipment.objects.filter(is_active=True, is_deleted=False)
    else:
        equipment_qs = Equipment.objects.filter(is_active=True, is_deleted=False)
    context = {'equipment_list': equipment_qs}
    return render(request, 'reservation/equipment_list.html', context)


def equipment_detail(request, equipment_id):
    try:
        equipment = Equipment.objects.get(id=equipment_id, is_deleted=False)
    except Equipment.DoesNotExist:
        raise Http404('Equipment not found')
    # Enforce role and ownership boundaries
    from .utils import is_gso_admin, is_computer_center_admin
    if request.user.is_authenticated and request.user.is_staff and not request.user.is_superuser:
        if equipment.equipment_type == 'gso' and is_gso_admin(request.user):
            # Equipment admins are allowed by role; no per-object ownership enforced
                return HttpResponse(status=403)
        if equipment.equipment_type == 'computer_center' and is_computer_center_admin(request.user):
            # Equipment admins are allowed by role; no per-object ownership enforced
                return HttpResponse(status=403)
    context = {'equipment': equipment}
    return render(request, 'reservation/equipment_detail.html', context)


def equipment_availability_api(request):
    """API endpoint to return available quantities for equipment.
    Parameters: start, end (ISO datetime), optional equipment_id
    """
    from django.http import JsonResponse
    start = request.GET.get('start')
    end = request.GET.get('end')
    equipment_id = request.GET.get('equipment_id')

    # Basic validation
    if not start or not end:
        return JsonResponse({'error': 'start and end parameters required'}, status=400)

    try:
        from django.utils.dateparse import parse_datetime
        start_dt = parse_datetime(start)
        end_dt = parse_datetime(end)
        if start_dt is None or end_dt is None:
            raise ValueError
    except Exception:
        return JsonResponse({'error': 'Invalid date format. Use ISO format.'}, status=400)

    data = {}
    qs = Equipment.objects.filter(is_active=True, is_deleted=False)
    if equipment_id:
        qs = qs.filter(id=equipment_id)

    for eq in qs:
        data[eq.id] = {'name': eq.name, 'equipment_type': eq.equipment_type, 'available': eq.available_quantity(start_dt, end_dt)}

    return JsonResponse({'availability': data})


def facility_availability_api(request):
    """Return availability for facilities in a given datetime range."""
    start = request.GET.get('start')
    end = request.GET.get('end')
    if not start or not end:
        return JsonResponse({'error': 'start and end parameters required'}, status=400)
    try:
        start_dt = parse_datetime(start)
        end_dt = parse_datetime(end)
        if start_dt is None or end_dt is None:
            raise ValueError
    except Exception:
        return JsonResponse({'error': 'Invalid date format. Use ISO format.'}, status=400)

    data = {}
    qs = Facility.objects.filter(is_active=True, is_deleted=False)
    for f in qs:
        # Consider reservation blocking when a confirmed reservation overlaps the time
        blocking = Reservation.objects.filter(
            Q(facilities=f),
            status='confirmed',
            start_time__lt=end_dt,
            end_time__gt=start_dt
        ).exists()
        data[f.id] = {'name': f.name, 'available': not blocking, 'capacity': f.capacity}
    return JsonResponse({'availability': data})


@login_required
def equipment_reserve(request, equipment_id):
    """Endpoint to reserve equipment as part of an existing reservation.
    Expects POST with reservation_id and quantity.
    """
    from django.http import JsonResponse
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    quantity = int(request.POST.get('quantity', 0))
    reservation_id = request.POST.get('reservation_id')

    try:
        equipment = Equipment.objects.get(id=equipment_id, is_active=True, is_deleted=False)
    except Equipment.DoesNotExist:
        return JsonResponse({'error': 'Equipment not found'}, status=404)

    try:
        reservation = Reservation.objects.get(id=reservation_id, user=request.user)
    except Reservation.DoesNotExist:
        return JsonResponse({'error': 'Reservation not found'}, status=404)

    available = equipment.available_quantity(reservation.start_time, reservation.end_time, exclude_reservation_id=reservation.id)
    if quantity <= 0:
        return JsonResponse({'error': 'Invalid quantity'}, status=400)

    if quantity > available:
        return JsonResponse({'suggested_max': available, 'error': 'Requested quantity exceeds available'}, status=400)

    er = EquipmentReservation.objects.create(equipment=equipment, reservation=reservation, quantity=quantity, status='pending')
    log_activity(user=request.user, action='create', content_type='equipment_reservation', object_id=er.id, object_name=f'{equipment.name} x{quantity}', description=f'User requested equipment for reservation {reservation.id}')
    return JsonResponse({'ok': True, 'equipment_reservation_id': er.id})


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_approve_equipment(request, equipment_reservation_id):
    try:
        er = EquipmentReservation.objects.get(id=equipment_reservation_id)
    except EquipmentReservation.DoesNotExist:
        raise Http404('Equipment reservation not found')

    # Permission check: GSO vs Computer Center admin
    from .utils import is_gso_admin, is_computer_center_admin, update_reservation_approval_flags
    eq_type = er.equipment.equipment_type
    if eq_type == 'gso' and not is_gso_admin(request.user):
        messages.error(request, 'You are not authorized to approve GSO equipment reservations.')
        return redirect('reservations')
    if eq_type == 'computer_center' and not is_computer_center_admin(request.user):
        messages.error(request, 'You are not authorized to approve Computer Center equipment reservations.')
        return redirect('reservations')
    # Role-based authorization already checked above; superuser bypass allowed

    er.status = 'approved'
    er.save()

    # Update reservation approval flags based on equipment reservations
    update_reservation_approval_flags(er.reservation)

    create_notification(user=er.reservation.user, notification_type='reservation_approved', title='Equipment approved', message=f'Equipment {er.equipment.name} x{er.quantity} approved for reservation {er.reservation.id}', related_object_type='equipment_reservation', related_object_id=er.id)
    messages.success(request, 'Equipment reservation approved')
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json' or request.headers.get('accept') == 'application/json':
        return JsonResponse({'ok': True})
    return redirect('reservations')


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_approve_reservation_facility(request, reservation_id):
    try:
        reservation = Reservation.objects.get(id=reservation_id)
    except Reservation.DoesNotExist:
        raise Http404('Reservation not found')
    # Facility admin check
    from .utils import is_facility_admin, update_reservation_approval_flags
    if not is_facility_admin(request.user):
        messages.error(request, 'You are not authorized to approve facility reservations.')
        return redirect('reservations')
    if not (request.user.is_superuser or is_facility_admin(request.user)):
        messages.error(request, 'You do not manage this facility.')
        return redirect('reservations')
    # Optional facility_id in POST to approve a single facility for this reservation
    facility_id = request.POST.get('facility_id')
    if facility_id:
        try:
            fr = FacilityReservation.objects.get(reservation=reservation, facility_id=facility_id)
        except FacilityReservation.DoesNotExist:
            messages.error(request, 'Facility not associated with reservation')
            return redirect('reservations')
        fr.status = 'approved'
        fr.save(update_fields=['status'])
        approved_names = [fr.facility.name]
    else:
        reservation.facility_reservations.update(status='approved')
        approved_names = [f.name for f in reservation.facilities.all()]
    # After facility approval(s), update flags
    update_reservation_approval_flags(reservation)
    fac_list_str = ', '.join(approved_names)
    create_notification(user=reservation.user, notification_type='reservation_approved', title='Facility approved', message=f'Facility approval recorded for {fac_list_str} for reservation {reservation.id}', related_object_type='reservation', related_object_id=reservation.id)
    messages.success(request, 'Reservation facility approval recorded')
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json' or request.headers.get('accept') == 'application/json':
        return JsonResponse({'ok': True})
    return redirect('reservations')


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_reject_reservation_facility(request, reservation_id):
    try:
        reservation = Reservation.objects.get(id=reservation_id)
    except Reservation.DoesNotExist:
        raise Http404('Reservation not found')
    from .utils import is_facility_admin
    if not is_facility_admin(request.user):
        messages.error(request, 'You are not authorized to reject facility reservations.')
        return redirect('reservations')
    if not (request.user.is_superuser or is_facility_admin(request.user)):
        messages.error(request, 'You do not manage this facility.')
        return redirect('reservations')
    # Optional facility_id to reject a single facility
    facility_id = request.POST.get('facility_id')
    if facility_id:
        try:
            fr = FacilityReservation.objects.get(reservation=reservation, facility_id=facility_id)
        except FacilityReservation.DoesNotExist:
            messages.error(request, 'Facility not associated with reservation')
            return redirect('reservations')
        fr.status = 'rejected'
        fr.save(update_fields=['status'])
        rejected_names = [fr.facility.name]
    else:
        reservation.facility_reservations.update(status='rejected')
        rejected_names = [f.name for f in reservation.facilities.all()]
    # Mark reservation rejected if any facility rejected (business rule)
    reservation.status = 'rejected'
    reservation.save(update_fields=['status'])
    fac_list_str = ', '.join(rejected_names)
    create_notification(user=reservation.user, notification_type='reservation_rejected', title='Reservation rejected', message=f'Your reservation {reservation.id} was rejected for {fac_list_str}', related_object_type='reservation', related_object_id=reservation.id)
    messages.error(request, 'Reservation rejected')
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json' or request.headers.get('accept') == 'application/json':
        return JsonResponse({'ok': True})
    return redirect('reservations')


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_reject_equipment(request, equipment_reservation_id):
    try:
        er = EquipmentReservation.objects.get(id=equipment_reservation_id)
    except EquipmentReservation.DoesNotExist:
        raise Http404('Equipment reservation not found')

    from .utils import is_gso_admin, is_computer_center_admin, update_reservation_approval_flags
    eq_type = er.equipment.equipment_type
    if eq_type == 'gso' and not is_gso_admin(request.user):
        messages.error(request, 'You are not authorized to reject GSO equipment reservations.')
        return redirect('reservations')
    if eq_type == 'computer_center' and not is_computer_center_admin(request.user):
        messages.error(request, 'You are not authorized to reject Computer Center equipment reservations.')
        return redirect('reservations')
    # Role-based authorization already checked above; superuser bypass allowed

    er.status = 'rejected'
    er.save()
    # Update reservation flags
    update_reservation_approval_flags(er.reservation)
    create_notification(user=er.reservation.user, notification_type='reservation_rejected', title='Equipment rejected', message=f'Equipment {er.equipment.name} request was rejected for reservation {er.reservation.id}', related_object_type='equipment_reservation', related_object_id=er.id)
    messages.error(request, 'Equipment reservation rejected')
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json' or request.headers.get('accept') == 'application/json':
        return JsonResponse({'ok': True})
    return redirect('reservations')


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_cancel_reservation(request, reservation_id):
    """Cancel a reservation; only facility admin that manages the facility or superuser may cancel."""
    try:
        reservation = Reservation.objects.get(id=reservation_id)
    except Reservation.DoesNotExist:
        return JsonResponse({'error': 'Reservation not found'}, status=404)
    from .utils import is_facility_admin
    if not (is_facility_admin(request.user) or request.user.is_superuser):
        return HttpResponse(status=403)
    # Ensure facility ownership if facility admin
    # Facility admins may cancel reservations by role membership; superuser bypass allowed
    # Only cancel if not already cancelled
    if reservation.status == 'cancelled':
        return JsonResponse({'ok': False, 'message': 'Reservation already cancelled'})
    reservation.status = 'cancelled'
    reservation.save(update_fields=['status'])
    from .utils import create_notification, log_activity
    create_notification(user=reservation.user, notification_type='reservation_rejected', title='Reservation cancelled', message=f'Your reservation {reservation.id} has been cancelled by an admin.', related_object_type='reservation', related_object_id=reservation.id)
    fac_names = ', '.join([f.name for f in reservation.facilities.all()])
    log_activity(user=request.user, action='update', content_type='reservation', object_id=reservation.id, object_name=f'{fac_names} - {reservation.user.username}', description='Reservation cancelled by admin')
    return JsonResponse({'ok': True})


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_clear_equipment(request, equipment_reservation_id):
    """Mark equipment reservation as post_event_cleared. Only authorized admins managing the equipment may clear."""
    try:
        er = EquipmentReservation.objects.get(id=equipment_reservation_id)
    except EquipmentReservation.DoesNotExist:
        return JsonResponse({'error': 'Equipment reservation not found'}, status=404)
    from .utils import is_gso_admin, is_computer_center_admin
    eq = er.equipment
    # Role check by equipment type
    if eq.equipment_type == 'gso' and not is_gso_admin(request.user):
        return HttpResponse(status=403)
    if eq.equipment_type == 'computer_center' and not is_computer_center_admin(request.user):
        return HttpResponse(status=403)
    # Role-based authorization already checked above; superuser bypass allowed
    er.post_event_cleared = True
    er.cleared_by = request.user
    from django.utils import timezone
    er.cleared_at = timezone.now()
    er.save(update_fields=['post_event_cleared', 'cleared_by', 'cleared_at'])
    from .utils import create_notification, log_activity
    create_notification(user=er.reservation.user, notification_type='reservation_approved', title='Equipment cleared', message=f'Equipment {er.equipment.name} cleared (post-event) for reservation {er.reservation.id}', related_object_type='equipment_reservation', related_object_id=er.id)
    log_activity(user=request.user, action='update', content_type='equipment_reservation', object_id=er.id, object_name=f'{er.equipment.name}', description='Equipment post-event cleared')
    return JsonResponse({'ok': True})


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_soft_delete_facility_view(request, facility_id):
    """Soft-delete a facility after checking for blocking reservations. Requires facility manager role."""
    try:
        facility = Facility.objects.get(id=facility_id)
    except Facility.DoesNotExist:
        return JsonResponse({'error': 'Facility not found'}, status=404)
    from .utils import is_facility_admin
    if not (is_facility_admin(request.user) or request.user.is_superuser):
        return HttpResponse(status=403)
    # Facility admins may soft-delete facilities by role membership; superuser bypass allowed
    has_ongoing = Reservation.objects.filter(facilities=facility, status='confirmed').exists()
    if has_ongoing:
        return JsonResponse({'error': 'blocked', 'message': 'Cannot delete facility while there are confirmed reservations.'}, status=400)
    facility.is_deleted = True
    facility.is_active = False
    facility.save(update_fields=['is_deleted', 'is_active'])
    from .utils import log_activity
    log_activity(user=request.user, action='delete', content_type='facility', object_id=facility.id, object_name=facility.name, description='Facility soft-deleted via admin dashboard')
    return JsonResponse({'ok': True})


@login_required(login_url='home')
@user_passes_test(lambda u: u.is_staff, login_url='home')
def admin_soft_delete_equipment_view(request, equipment_id):
    """Soft-delete equipment, ensuring no approved blocking reservations exist and that the user manages the equipment."""
    try:
        equipment = Equipment.objects.get(id=equipment_id)
    except Equipment.DoesNotExist:
        return JsonResponse({'error': 'Equipment not found'}, status=404)
    from .utils import is_gso_admin, is_computer_center_admin
    # Role check
    if equipment.equipment_type == 'gso' and not is_gso_admin(request.user):
        return HttpResponse(status=403)
    if equipment.equipment_type == 'computer_center' and not is_computer_center_admin(request.user):
        return HttpResponse(status=403)
    # Role-based authorization already checked above; superuser bypass allowed
    blocking = equipment.reservations.filter(status='approved').exists()
    if blocking:
        return JsonResponse({'error': 'blocked', 'message': 'Cannot delete equipment with approved reservations.'}, status=400)
    equipment.is_deleted = True
    equipment.is_active = False
    equipment.save(update_fields=['is_deleted', 'is_active'])
    from .utils import log_activity
    log_activity(user=request.user, action='delete', content_type='equipment', object_id=equipment.id, object_name=equipment.name, description='Equipment soft-deleted via admin dashboard')
    return JsonResponse({'ok': True})


@login_required
def user_reservations(request):
    """List user's reservations (placeholder)."""
    context = {}
    return render(request, 'reservation/user_reservations.html', context)


@login_required
def user_analytics(request):
    """User analytics placeholder."""
    context = {}
    return render(request, 'reservation/user_analytics.html', context)


@login_required
def user_profile(request):
    """User profile placeholder."""
    context = {}
    return render(request, 'reservation/user_profile.html', context)


@login_required
def user_help(request):
    """Help/support placeholder."""
    context = {}
    return render(request, 'reservation/user_help.html', context)


@login_required
def new_reservation_screen(request):
    """New reservation screen placeholder with post-event clearance check."""
    # Block new reservations if the user has open post-checks or uncleared equipment reservations
    from .models import Reservation as R, EquipmentReservation as ER
    pending_post = R.objects.filter(user=request.user, status='needs_post_check').exists()
    uncleared_equipment = ER.objects.filter(reservation__user=request.user, status='approved', post_event_cleared=False).exists()
    if pending_post or uncleared_equipment:
        messages.error(request, 'You have pending post-event checks or uncleared equipment. Please complete your post-event clearance before creating a new reservation.')
        return redirect('user_dashboard')
    from django.utils import timezone
    now = timezone.now()
    # Show available facilities (filter active and not deleted)
    available_facilities = Facility.objects.filter(is_active=True, is_deleted=False)
    context = {'available_facilities': available_facilities}
    return render(request, 'reservation/new_reservation.html', context)


@login_required
def create_reservation(request):
    """Create a new reservation record (first step) returning the reservation id for equipment linking.
    Expected POST: facility_id, start (ISO), end (ISO), notes (optional)
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    # Support multiple facilities via facilities[] POST param
    facilities = request.POST.getlist('facilities[]') or request.POST.getlist('facilities')
    start = request.POST.get('start')
    end = request.POST.get('end')
    notes = request.POST.get('notes', '')
    if not facilities or not start or not end:
        return JsonResponse({'error': 'Missing required parameters'}, status=400)

    # Validate facilities and collect objects
    facility_objs = []
    for fid in facilities:
        try:
            f = Facility.objects.get(id=fid, is_deleted=False, is_active=True)
            facility_objs.append(f)
        except Facility.DoesNotExist:
            return JsonResponse({'error': 'Facility not found', 'facility_id': fid}, status=404)
    try:
        start_dt = parse_datetime(start)
        end_dt = parse_datetime(end)
        if not start_dt or not end_dt:
            raise ValueError
    except Exception:
        return JsonResponse({'error': 'Invalid start or end datetime'}, status=400)
    # Ensure user has no pending post-event clearance
    from .models import Reservation as R, EquipmentReservation as ER
    if R.objects.filter(user=request.user, status='needs_post_check').exists() or ER.objects.filter(reservation__user=request.user, status='approved', post_event_cleared=False).exists():
        return JsonResponse({'error': 'Pending post-event checks or uncleared equipment exists'}, status=403)
    # Ensure selected facilities are available for the requested time (no confirmed overlapping reservations)
    from django.db.models import Q
    for f in facility_objs:
        blocking = Reservation.objects.filter(
            Q(facilities=f),
            status='confirmed',
            start_time__lt=end_dt,
            end_time__gt=start_dt
        ).exists()
        if blocking:
            return JsonResponse({'error': 'Facility not available', 'facility_id': f.id}, status=400)

    # Create reservation (legacy `facility` FK is nullable; use facilities through model for associations)
    r = Reservation.objects.create(user=request.user, start_time=start_dt, end_time=end_dt, notes=notes)
    from .models import FacilityReservation
    for f in facility_objs:
        FacilityReservation.objects.create(reservation=r, facility=f)
    # Notify Facility Admin group (use first member if present) otherwise the creating user
    from django.contrib.auth.models import Group
    fac_group = Group.objects.filter(name='Facility Admin').first()
    recipient = fac_group.user_set.first() if fac_group and fac_group.user_set.exists() else request.user
    fac_names = ', '.join([f.name for f in facility_objs])
    create_notification(user=recipient, notification_type='reservation_created', title='New reservation', message=f'New reservation {r.id} created for {fac_names}', related_object_type='reservation', related_object_id=r.id)
    return JsonResponse({'ok': True, 'reservation_id': r.id})


@login_required
def user_notifications(request):
    """User notifications placeholder."""
    context = {}
    return render(request, 'reservation/user_notifications.html', context)


@login_required
def calendar_events_api(request):
    """Return approved reservation events within a time range, with visibility based on user role.
    Students: title only
    Faculty/Admin: full details
    Computer Center Admin: see equipment reservations for their scope
    """
    start = request.GET.get('start')
    end = request.GET.get('end')
    if not start or not end:
        return JsonResponse({'error': 'start and end required'}, status=400)
    try:
        start_dt = parse_datetime(start)
        end_dt = parse_datetime(end)
    except Exception:
        return JsonResponse({'error': 'invalid dates'}, status=400)

    qs = Reservation.objects.filter(status='confirmed', start_time__lt=end_dt, end_time__gt=start_dt)
    events = []
    is_staff = request.user.is_staff
    # Compute if the user is a computer center admin
    from .utils import is_computer_center_admin
    cc_admin = is_computer_center_admin(request.user)
    for r in qs:
        base = {
            'id': r.id,
            'start': r.start_time.isoformat(),
            'end': r.end_time.isoformat(),
        }
        fac_names = ', '.join([f.name for f in r.facilities.all()])
        fac_ids = [f.id for f in r.facilities.all()]
        if not is_staff and not cc_admin:
            # student view - only title
            base['title'] = fac_names
        else:
            base.update({
                'title': fac_names + ' — ' + r.user.username,
                'status': r.status,
                'notes': r.notes,
                'user_id': r.user.id,
                'facility_ids': fac_ids,
            })
        if cc_admin:
            # include equipment reservations for computer center admins (limited to their equipment)
            equipment_data = []
            for er in r.equipment_reservations.filter(equipment__equipment_type='computer_center'):
                equipment_data.append({
                    'id': er.id,
                    'equipment': er.equipment.name,
                    'quantity': er.quantity,
                    'status': er.status,
                })
            base['equipment'] = equipment_data
        events.append(base)
    return JsonResponse({'events': events})


@login_required
def user_pending_reservations(request):
    """Pending approvals placeholder."""
    context = {}
    return render(request, 'reservation/user_pending.html', context)
