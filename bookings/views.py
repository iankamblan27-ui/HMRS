from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Room, Booking, BlockedDate, Payment, ChatConversation, ChatMessage
import json
from datetime import date, timedelta
from django.db.models import Sum, Count


def home(request):
    rooms = Room.objects.filter(is_available=True)[:6]
    return render(request, 'home.html', {'rooms': rooms})


def about(request):
    return render(request, 'about.html')


def contact(request):
    if request.method == 'POST':
        messages.success(request, "Thank you! We'll get back to you shortly at 09399021473.")
        return redirect('/contact/')
    return render(request, 'contact.html')


def rooms_list(request):
    all_rooms = Room.objects.filter(is_available=True)
    context = {
        'rooms': all_rooms,
        'kubo_rooms':  all_rooms.filter(room_type__in=['cottage', 'big_kubo', 'gazebo']),
        'hotel_rooms': all_rooms.filter(room_type__in=['single_room', 'twin_bed', 'family_room']),
        'karaoke_rooms': all_rooms.filter(room_type='karaoke'),
    }
    return render(request, 'rooms.html', context)


def room_detail(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    amenities = [a.strip() for a in room.amenities.split(',') if a.strip()]
    return render(request, 'room_detail.html', {'room': room, 'amenities': amenities})


def get_booked_dates(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    bookings = Booking.objects.filter(
        room=room, status__in=['pending', 'confirmed']
    ).values('check_in', 'check_out')
    booked_ranges = [
        {'check_in': str(b['check_in']), 'check_out': str(b['check_out'])}
        for b in bookings
    ]
    return JsonResponse({'booked_ranges': booked_ranges})


@login_required
@csrf_exempt
def create_booking(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            room = Room.objects.get(id=data['room_id'])
            booking = Booking.objects.create(
                room=room,
                guest_name=data.get('guest_name', f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username),
                guest_email=data.get('guest_email', request.user.email),
                guest_phone=data['guest_phone'],
                check_in=data['check_in'],
                check_out=data['check_out'],
                guests=data['guests'],
                total_price=data['total_price'],
                special_requests=data.get('special_requests', '')
            )
            return JsonResponse({'success': True, 'booking_id': booking.id})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    return JsonResponse({'error': 'Invalid request method'}, status=405)


# ── Auth ──────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        try:
            user_obj = User.objects.get(email=email)
            user = authenticate(request, username=user_obj.username, password=password)
        except User.DoesNotExist:
            user = None
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('/panel/' if user.is_staff else '/dashboard/')
        else:
            messages.error(request, 'Invalid email or password.')
    return render(request, 'auth/login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'auth/register.html')
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'auth/register.html')
        base_username = email.split('@')[0]
        username = base_username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1
        User.objects.create_user(
            username=username, email=email, password=password,
            first_name=first_name, last_name=last_name
        )
        messages.success(request, 'Account created! Please sign in.')
        return redirect('/login/')
    return render(request, 'auth/register.html')


def logout_view(request):
    logout(request)
    return redirect('/')


# ── Dashboard ─────────────────────────────────────────────────────────────────

@login_required
def dashboard_view(request):
    if request.user.is_staff:
        return redirect('/panel/')
    bookings = Booking.objects.filter(guest_email=request.user.email).select_related('room').order_by('-created_at')
    return render(request, 'dashboard/customer_dashboard.html', {
        'bookings': bookings,
        'total_bookings':  bookings.count(),
        'pending_count':   bookings.filter(status='pending').count(),
        'confirmed_count': bookings.filter(status='confirmed').count(),
    })


@login_required
def update_booking_status(request, booking_id):
    if not request.user.is_staff:
        messages.error(request, 'Permission denied.')
        return redirect('/dashboard/')
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        admin_notes = request.POST.get('admin_notes', '')
        admin_discount = request.POST.get('admin_discount', 0)
        if new_status in dict(Booking.STATUS_CHOICES):
            booking.status = new_status
            booking.admin_notes = admin_notes
            try:
                booking.admin_discount = float(admin_discount)
            except ValueError:
                booking.admin_discount = 0
            booking.save()
            messages.success(request, f'Booking #{booking.id} updated.')
    next_url = request.POST.get('next', '/panel/bookings/')
    return redirect(next_url)


@login_required
def booking_detail_view(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if not request.user.is_staff and booking.guest_email != request.user.email:
        messages.error(request, 'Permission denied.')
        return redirect('/dashboard/')
    return render(request, 'booking_detail.html', {
        'booking': booking,
        'can_edit': request.user.is_staff,
        'status_choices': Booking.STATUS_CHOICES,
    })


@login_required
def booking_pass_view(request, booking_id):
    """Display the booking confirmation pass with QR code"""
    booking = get_object_or_404(Booking, id=booking_id)

    # Permission check
    if not request.user.is_staff and booking.guest_email != request.user.email:
        messages.error(request, 'Permission denied.')
        return redirect('/dashboard/')

    # Guests can only view confirmed passes; staff can preview any
    if not request.user.is_staff and booking.status != 'confirmed':
        messages.warning(request, 'Your booking must be confirmed before you can view the pass.')
        return redirect(f'/booking/{booking_id}/')

    # Generate codes if missing (confirmed or staff preview)
    if booking.status == 'confirmed':
        if not booking.confirmation_code:
            booking.generate_confirmation_code()
        if not booking.qr_code_data:
            booking.generate_qr_data()

    return render(request, 'booking_pass.html', {
        'booking': booking,
        'is_preview': request.user.is_staff and booking.status != 'confirmed',
    })


# ── Admin Panel ───────────────────────────────────────────────────────────────

def staff_required(view_func):
    """Decorator: redirect non-staff to dashboard."""
    from functools import wraps
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f'/login/?next={request.path}')
        if not request.user.is_staff:
            messages.error(request, 'Access denied.')
            return redirect('/dashboard/')
        return view_func(request, *args, **kwargs)
    return wrapper


@staff_required
def panel_dashboard(request):
    today = date.today()
    all_bookings = Booking.objects.select_related('room').order_by('-created_at')

    # ── Period filter ──────────────────────────────────────────────────────────
    period = request.GET.get('period', 'month')

    if period == 'today':
        period_start = today
        period_label = 'Today'
    elif period == 'week':
        period_start = today - timedelta(days=today.weekday())
        period_label = 'This Week'
    elif period == 'month':
        period_start = today.replace(day=1)
        period_label = 'This Month'
    elif period == 'year':
        period_start = today.replace(month=1, day=1)
        period_label = 'This Year'
    else:
        period_start = None
        period_label = 'All Time'

    paid_statuses = ['confirmed', 'completed']

    if period_start:
        period_qs = all_bookings.filter(created_at__date__gte=period_start)
    else:
        period_qs = all_bookings

    period_revenue   = period_qs.filter(status__in=paid_statuses).aggregate(t=Sum('total_price'))['t'] or 0
    period_bookings  = period_qs.count()
    period_guests    = period_qs.filter(status__in=paid_statuses).aggregate(t=Sum('guests'))['t'] or 0
    period_confirmed = period_qs.filter(status='confirmed').count()
    period_cancelled = period_qs.filter(status='cancelled').count()

    # ── Chart data ─────────────────────────────────────────────────────────────
    import json as _json
    from django.db.models.functions import TruncDate, TruncMonth

    # Last 30 days — daily bookings & revenue
    thirty_days_ago = today - timedelta(days=29)
    daily_qs = (
        all_bookings
        .filter(created_at__date__gte=thirty_days_ago)
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(count=Count('id'), revenue=Sum('total_price'))
        .order_by('day')
    )
    daily_map = {str(r['day']): {'count': r['count'], 'revenue': float(r['revenue'] or 0)} for r in daily_qs}
    daily_labels, daily_counts, daily_revenues = [], [], []
    for i in range(30):
        d = thirty_days_ago + timedelta(days=i)
        ds = str(d)
        daily_labels.append(d.strftime('%b %d'))
        daily_counts.append(daily_map.get(ds, {}).get('count', 0))
        daily_revenues.append(daily_map.get(ds, {}).get('revenue', 0))

    # Bookings by status (donut)
    status_data = {
        'Pending':   all_bookings.filter(status='pending').count(),
        'Confirmed': all_bookings.filter(status='confirmed').count(),
        'Completed': all_bookings.filter(status='completed').count(),
        'Cancelled': all_bookings.filter(status='cancelled').count(),
    }

    # Revenue by facility (bar)
    room_revenue = (
        all_bookings.filter(status__in=paid_statuses)
        .values('room__name')
        .annotate(rev=Sum('total_price'))
        .order_by('-rev')[:6]
    )
    room_labels   = [r['room__name'] for r in room_revenue]
    room_revenues = [float(r['rev'] or 0) for r in room_revenue]

    context = {
        'section': 'dashboard',
        'period': period,
        'period_label': period_label,
        'period_revenue':   period_revenue,
        'period_bookings':  period_bookings,
        'period_guests':    period_guests,
        'period_confirmed': period_confirmed,
        'period_cancelled': period_cancelled,
        'total_bookings':     all_bookings.count(),
        'pending_bookings':   all_bookings.filter(status='pending').count(),
        'confirmed_bookings': all_bookings.filter(status='confirmed').count(),
        'cancelled_bookings': all_bookings.filter(status='cancelled').count(),
        'completed_bookings': all_bookings.filter(status='completed').count(),
        'total_users':        User.objects.filter(is_staff=False).count(),
        'recent_bookings':    period_qs[:8],
        'upcoming_checkins':  all_bookings.filter(status='confirmed', check_in__gte=today, check_in__lte=today+timedelta(days=7)).order_by('check_in')[:6],
        'popular_rooms':      Room.objects.annotate(booking_count=Count('booking')).order_by('-booking_count')[:5],
        'today': today,
        # Chat conversations
        'recent_chats':       ChatConversation.objects.filter(status='open').order_by('-last_message_at')[:5],
        'total_unread_chats': sum(chat.get_unread_count() for chat in ChatConversation.objects.filter(status='open')),
        # Chart JSON
        'chart_daily_labels':   _json.dumps(daily_labels),
        'chart_daily_counts':   _json.dumps(daily_counts),
        'chart_daily_revenues': _json.dumps(daily_revenues),
        'chart_status_labels':  _json.dumps(list(status_data.keys())),
        'chart_status_data':    _json.dumps(list(status_data.values())),
        'chart_room_labels':    _json.dumps(room_labels),
        'chart_room_revenues':  _json.dumps(room_revenues),
    }
    return render(request, 'panel/dashboard.html', context)


@staff_required
def panel_bookings(request):
    qs = Booking.objects.select_related('room').prefetch_related('payments').order_by('-created_at')

    # Bulk delete
    if request.method == 'POST':
        action = request.POST.get('action')
        ids = request.POST.getlist('selected_ids')
        if action == 'delete' and ids:
            deleted, _ = Booking.objects.filter(id__in=ids).delete()
            messages.success(request, f'{deleted} booking{"s" if deleted != 1 else ""} deleted.')
        return redirect(request.get_full_path())

    # Period filter
    from datetime import date as _date
    today = _date.today()
    period = request.GET.get('period', '')
    if period == 'today':
        qs = qs.filter(created_at__date=today)
    elif period == 'week':
        week_start = today - timedelta(days=today.weekday())
        qs = qs.filter(created_at__date__gte=week_start)
    elif period == 'month':
        qs = qs.filter(created_at__year=today.year, created_at__month=today.month)
    elif period == 'year':
        qs = qs.filter(created_at__year=today.year)

    # Status filter
    status_filter = request.GET.get('status', '')
    search = request.GET.get('q', '').strip()
    if status_filter:
        qs = qs.filter(status=status_filter)
    if search:
        from django.db.models import Q
        qs = qs.filter(
            Q(guest_name__icontains=search) |
            Q(guest_email__icontains=search) |
            Q(guest_phone__icontains=search)
        )

    context = {
        'section': 'bookings',
        'bookings': qs,
        'status_filter': status_filter,
        'search': search,
        'total': qs.count(),
        'status_choices': Booking.STATUS_CHOICES,
        'period': period,
    }
    return render(request, 'panel/bookings.html', context)


@staff_required
def panel_booking_calendar(request):
    from datetime import date, timedelta
    from collections import defaultdict

    # Which month to show
    today = date.today()
    year  = int(request.GET.get('year',  today.year))
    month = int(request.GET.get('month', today.month))

    # Build month date range
    first_day = date(year, month, 1)
    if month == 12:
        last_day = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        last_day = date(year, month + 1, 1) - timedelta(days=1)

    # Prev / next month
    prev_month = (first_day - timedelta(days=1)).replace(day=1)
    next_month = (last_day + timedelta(days=1)).replace(day=1)

    # All active bookings overlapping this month
    bookings = Booking.objects.filter(
        status__in=['pending', 'confirmed'],
        check_in__lte=last_day,
        check_out__gt=first_day,
    ).select_related('room').order_by('check_in')
    
    # Get blocked dates for this month
    blocked_dates = BlockedDate.objects.filter(
        date__gte=first_day,
        date__lte=last_day
    ).select_related('room')
    
    # Build blocked dates dict
    blocked_dict = {}
    for bd in blocked_dates:
        date_str = str(bd.date)
        if date_str not in blocked_dict:
            blocked_dict[date_str] = []
        blocked_dict[date_str].append(bd)

    # Build day-by-day occupancy data
    day_data = {}
    day_checkins = {}
    day_checkouts = {}
    room_occupancy = {}
    
    current = first_day
    while current <= last_day:
        day_data[str(current)] = []
        day_checkins[str(current)] = []
        day_checkouts[str(current)] = []
        room_occupancy[str(current)] = {}
        current += timedelta(days=1)

    for b in bookings:
        # Track check-in and check-out days
        checkin_str = str(b.check_in)
        checkout_str = str(b.check_out)
        
        if first_day <= b.check_in <= last_day:
            if checkin_str not in day_checkins:
                day_checkins[checkin_str] = []
            day_checkins[checkin_str].append(b)
            
        if first_day <= b.check_out <= last_day:
            if checkout_str not in day_checkouts:
                day_checkouts[checkout_str] = []
            day_checkouts[checkout_str].append(b)
            
        # Add booking to each day it spans
        d = max(b.check_in, first_day)
        while d < b.check_out and d <= last_day:
            day_str = str(d)
            if day_str in day_data:
                day_data[day_str].append(b)
                if day_str not in room_occupancy:
                    room_occupancy[day_str] = {}
                if b.room.id not in room_occupancy[day_str]:
                    room_occupancy[day_str][b.room.id] = 0
                room_occupancy[day_str][b.room.id] += 1
            d += timedelta(days=1)

    # Build calendar weeks with enhanced day info
    weeks = []
    week = []
    pad = first_day.weekday()  # Mon start
    for _ in range(pad):
        week.append(None)
    current = first_day
    while current <= last_day:
        day_str = str(current)
        day_info = {
            'date': current,
            'bookings': day_data.get(day_str, []),
            'checkins': day_checkins.get(day_str, []),
            'checkouts': day_checkouts.get(day_str, []),
            'room_occ': room_occupancy.get(day_str, {}),
            'blocked': blocked_dict.get(day_str, []),
        }
        week.append(day_info)
        if len(week) == 7:
            weeks.append(week)
            week = []
        current += timedelta(days=1)
    if week:
        while len(week) < 7:
            week.append(None)
        weeks.append(week)

    # All rooms for filter
    rooms = Room.objects.all().order_by('name')
    filter_room = request.GET.get('room_id', '')

    context = {
        'section': 'bookings',
        'weeks': weeks,
        'day_data': day_data,
        'day_checkins': day_checkins,
        'day_checkouts': day_checkouts,
        'room_occupancy': room_occupancy,
        'today': today,
        'year': year,
        'month': month,
        'month_name': first_day.strftime('%B %Y'),
        'prev_year': prev_month.year,
        'prev_month': prev_month.month,
        'next_year': next_month.year,
        'next_month': next_month.month,
        'rooms': rooms,
        'filter_room': filter_room,
        'bookings': bookings,
    }
    return render(request, 'panel/booking_calendar.html', context)


@staff_required
def panel_booking_detail(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)

    # Define allowed forward transitions — no going back to pending once confirmed
    ALLOWED_TRANSITIONS = {
        'pending':   ['confirmed', 'cancelled'],
        'confirmed': ['completed', 'cancelled'],
        'completed': [],
        'cancelled': [],
    }

    if request.method == 'POST':
        new_status = request.POST.get('status')
        admin_notes = request.POST.get('admin_notes', '')
        admin_discount = request.POST.get('admin_discount', 0)

        allowed = ALLOWED_TRANSITIONS.get(booking.status, [])

        if new_status and new_status != booking.status:
            if new_status not in allowed:
                messages.error(request, f'Cannot change status from "{booking.get_status_display()}" to "{dict(Booking.STATUS_CHOICES).get(new_status)}".')
                return redirect(f'/panel/bookings/{booking.id}/')
            booking.status = new_status

        booking.admin_notes = admin_notes
        try:
            booking.admin_discount = float(admin_discount)
        except ValueError:
            booking.admin_discount = 0
        booking.save()
        messages.success(request, f'Booking #{booking.id} updated to {booking.get_status_display()}.')

        # If request came from the list, go back there
        next_url = request.POST.get('next', f'/panel/bookings/{booking.id}/')
        return redirect(next_url)

    allowed_next = ALLOWED_TRANSITIONS.get(booking.status, [])

    return render(request, 'panel/booking_detail.html', {
        'section': 'bookings',
        'booking': booking,
        'status_choices': Booking.STATUS_CHOICES,
        'allowed_next': allowed_next,
    })


@staff_required
def panel_customers(request):
    search = request.GET.get('q', '').strip()
    customers = User.objects.filter(is_staff=False).order_by('-date_joined')
    if search:
        from django.db.models import Q
        customers = customers.filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(email__icontains=search)
        )

    # Annotate booking count per customer
    customer_data = []
    for c in customers:
        b = Booking.objects.filter(guest_email=c.email)
        customer_data.append({
            'user': c,
            'total_bookings': b.count(),
            'total_spent': b.filter(status__in=['confirmed','completed']).aggregate(t=Sum('total_price'))['t'] or 0,
            'last_booking': b.order_by('-created_at').first(),
        })

    return render(request, 'panel/customers.html', {
        'section': 'customers',
        'customer_data': customer_data,
        'search': search,
        'total': customers.count(),
    })


@staff_required
def panel_customer_detail(request, user_id):
    customer = get_object_or_404(User, id=user_id, is_staff=False)
    bookings = Booking.objects.filter(guest_email=customer.email).select_related('room').order_by('-created_at')
    total_spent = bookings.filter(status__in=['confirmed','completed']).aggregate(t=Sum('total_price'))['t'] or 0
    return render(request, 'panel/customer_detail.html', {
        'section': 'customers',
        'customer': customer,
        'bookings': bookings,
        'total_spent': total_spent,
    })


@staff_required
def panel_rooms(request):
    rooms = Room.objects.annotate(booking_count=Count('booking')).order_by('name')
    return render(request, 'panel/rooms.html', {
        'section': 'rooms',
        'rooms': rooms,
    })


@staff_required
def panel_room_toggle(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if request.method == 'POST':
        room.is_available = not room.is_available
        room.save()
        status = 'available' if room.is_available else 'unavailable'
        messages.success(request, f'{room.name} marked as {status}.')
    return redirect('/panel/rooms/')


@staff_required
def panel_room_add(request):
    if request.method == 'POST':
        try:
            room = Room(
                name=request.POST.get('name'),
                room_type=request.POST.get('room_type'),
                description=request.POST.get('description'),
                price_per_night=request.POST.get('price_per_night'),
                capacity=request.POST.get('capacity'),
                amenities=request.POST.get('amenities', ''),
                is_available=request.POST.get('is_available') == 'on',
                discount_percent=request.POST.get('discount_percent') or 0,
                discount_active=request.POST.get('discount_active') == 'on',
                total_units=request.POST.get('total_units') or 1,
            )
            if 'image' in request.FILES:
                room.image = request.FILES['image']
            room.save()
            messages.success(request, f'"{room.name}" added successfully.')
            return redirect('/panel/rooms/')
        except Exception as e:
            messages.error(request, f'Error: {e}')
    return render(request, 'panel/room_form.html', {
        'section': 'rooms',
        'room_types': Room.ROOM_TYPES,
        'action': 'Add',
    })


@staff_required
def panel_room_edit(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if request.method == 'POST':
        try:
            room.name = request.POST.get('name')
            room.room_type = request.POST.get('room_type')
            room.description = request.POST.get('description')
            room.price_per_night = request.POST.get('price_per_night')
            room.capacity = request.POST.get('capacity')
            room.amenities = request.POST.get('amenities', '')
            room.is_available = request.POST.get('is_available') == 'on'
            room.discount_percent = request.POST.get('discount_percent') or 0
            room.discount_active = request.POST.get('discount_active') == 'on'
            room.total_units = request.POST.get('total_units') or 1
            if 'image' in request.FILES:
                room.image = request.FILES['image']
            elif request.POST.get('remove_image') == 'on' and room.image:
                room.image.delete(save=False)
                room.image = None
            room.save()
            messages.success(request, f'"{room.name}" updated successfully.')
            return redirect('/panel/rooms/')
        except Exception as e:
            messages.error(request, f'Error: {e}')
    return render(request, 'panel/room_form.html', {
        'section': 'rooms',
        'room': room,
        'room_types': Room.ROOM_TYPES,
        'action': 'Edit',
    })


@staff_required
def panel_room_delete(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    if request.method == 'POST':
        name = room.name
        if room.image:
            room.image.delete(save=False)
        room.delete()
        messages.success(request, f'"{name}" deleted.')
    return redirect('/panel/rooms/')


# ── Reservation Wizard ────────────────────────────────────────────────────────

def reserve_wizard(request):
    """Step 1 — pick facility, guests, dates"""
    rooms = Room.objects.filter(is_available=True).order_by('room_type', 'name')
    selected_room_id = request.GET.get('room_id', '')
    error = request.session.pop('reserve_error', None)
    return render(request, 'reserve/step1.html', {
        'rooms': rooms,
        'selected_room_id': selected_room_id,
        'error': error,
    })


def reserve_step2(request):
    """Step 2 — contact details"""
    if request.method != 'POST':
        return redirect('/reserve/')

    room_id   = request.POST.get('room_id', '').strip()
    check_in  = request.POST.get('check_in', '').strip()
    check_out = request.POST.get('check_out', '').strip()
    guests    = request.POST.get('guests', '').strip()
    total     = request.POST.get('total_price', '').strip()

    # Validate all fields present
    if not all([room_id, check_in, check_out, guests, total]):
        messages.error(request, 'Please select a facility and dates before continuing.')
        return redirect('/reserve/')

    # Validate total > 0
    try:
        if float(total) <= 0:
            messages.error(request, 'Invalid total price. Please select dates again.')
            return redirect('/reserve/')
    except ValueError:
        return redirect('/reserve/')

    room = get_object_or_404(Room, id=room_id)
    
    # Pre-fill user data if logged in
    user_data = {}
    if request.user.is_authenticated:
        user_data = {
            'guest_name': f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username,
            'guest_email': request.user.email,
        }
    
    return render(request, 'reserve/step2.html', {
        'room': room,
        'check_in': check_in,
        'check_out': check_out,
        'guests': guests,
        'total_price': total,
        **user_data,
    })


def reserve_step3(request):
    """Step 3 — payment method selection and final review"""
    if request.method != 'POST':
        return redirect('/reserve/')

    room_id     = request.POST.get('room_id', '').strip()
    check_in    = request.POST.get('check_in', '').strip()
    check_out   = request.POST.get('check_out', '').strip()
    guests      = request.POST.get('guests', '').strip()
    total_price = request.POST.get('total_price', '').strip()
    guest_name  = request.POST.get('guest_name', '').strip()
    guest_email = request.POST.get('guest_email', '').strip()
    guest_phone = request.POST.get('guest_phone', '').strip()
    special_requests = request.POST.get('special_requests', '').strip()

    # Validate all required fields
    if not all([room_id, check_in, check_out, guests, total_price, guest_name, guest_email, guest_phone]):
        messages.error(request, 'Please fill in all required fields.')
        return redirect('/reserve/')

    room = get_object_or_404(Room, id=room_id)
    
    return render(request, 'reserve/step3.html', {
        'room': room,
        'check_in': check_in,
        'check_out': check_out,
        'guests': guests,
        'total_price': total_price,
        'guest_name': guest_name,
        'guest_email': guest_email,
        'guest_phone': guest_phone,
        'special_requests': special_requests,
    })


def reserve_confirm(request):
    """Final step — save booking and redirect based on payment method"""
    if request.method != 'POST':
        return redirect('/reserve/')

    # Log all POST data for debugging
    print("=" * 60)
    print("RESERVE CONFIRM - POST DATA:")
    for key, value in request.POST.items():
        print(f"  {key}: {value}")
    print("=" * 60)

    try:
        room_id     = request.POST.get('room_id')
        check_in    = request.POST.get('check_in')
        check_out   = request.POST.get('check_out')
        guests      = request.POST.get('guests', '1')
        total_price = request.POST.get('total_price')
        guest_name  = request.POST.get('guest_name', '').strip()
        guest_email = request.POST.get('guest_email', '').strip()
        guest_phone = request.POST.get('guest_phone', '').strip()
        payment_method = request.POST.get('payment_method', 'cash')

        print(f"Parsed data:")
        print(f"  room_id: {room_id}")
        print(f"  check_in: {check_in}")
        print(f"  check_out: {check_out}")
        print(f"  guests: {guests}")
        print(f"  total_price: {total_price}")
        print(f"  guest_name: {guest_name}")
        print(f"  guest_email: {guest_email}")
        print(f"  guest_phone: {guest_phone}")
        print(f"  payment_method: {payment_method}")

        # Basic validation
        if not all([room_id, check_in, check_out, guest_name, guest_email, guest_phone]):
            print("❌ Validation failed - missing required fields")
            messages.error(request, 'Please fill in all required fields.')
            return redirect('/reserve/')

        room = get_object_or_404(Room, id=room_id)
        print(f"Found room: {room.name}")

        # Convert guests to int
        try:
            guests_int = int(guests)
        except (ValueError, TypeError):
            guests_int = 1
            
        # Convert total_price to decimal
        try:
            total_price_decimal = float(total_price)
        except (ValueError, TypeError):
            total_price_decimal = 0

        print(f"Creating booking...")
        
        # Use transaction to ensure data is saved
        from django.db import transaction
        
        with transaction.atomic():
            booking = Booking.objects.create(
                room=room,
                guest_name=guest_name,
                guest_email=guest_email,
                guest_phone=guest_phone,
                check_in=check_in,
                check_out=check_out,
                guests=guests_int,
                total_price=total_price_decimal,
                special_requests=request.POST.get('special_requests', ''),
                booking_source='website',
            )
            
            print(f"✅ Booking #{booking.id} created successfully!")
            print(f"   Guest: {booking.guest_name}")
            print(f"   Room: {booking.room.name}")
            print(f"   Check-in: {booking.check_in}")
            print(f"   Check-out: {booking.check_out}")
            print(f"   Total: ₱{booking.total_price}")
            print(f"   Status: {booking.status}")
            print(f"   Payment Status: {booking.payment_status}")
            
            # Verify it was saved
            verify = Booking.objects.filter(id=booking.id).first()
            if verify:
                print(f"✅ VERIFIED: Booking is in database!")
            else:
                print(f"❌ WARNING: Booking not found in database after creation!")
        
        messages.success(request, f'Booking #{booking.id} created successfully!')
        
        # Handle payment method
        if payment_method == 'gcash':
            # Store payment amount percentage in session
            payment_amount = request.POST.get('payment_amount', '100')
            try:
                payment_percentage = int(payment_amount)
                if payment_percentage not in [30, 100]:
                    payment_percentage = 100
            except (ValueError, TypeError):
                payment_percentage = 100
            
            request.session[f'payment_amount_{booking.id}'] = payment_percentage
            print(f"✓ Payment percentage stored in session: {payment_percentage}%")
            print(f"Redirecting to GCash payment...")
            return redirect(f'/payment/checkout/{booking.id}/')
        else:
            print(f"Redirecting to success page...")
            return redirect(f'/reserve/success/{booking.id}/')

    except Exception as e:
        print(f"❌ Error creating booking: {e}")
        import traceback
        traceback.print_exc()
        messages.error(request, f'Something went wrong: {e}')
        return redirect('/reserve/')

    except Exception as e:
        print(f"❌ Error creating booking: {e}")
        import traceback
        traceback.print_exc()
        messages.error(request, f'Something went wrong: {e}')
        return redirect('/reserve/')


def reserve_success(request, booking_id):
    """Show success page after booking created"""
    booking = get_object_or_404(Booking, id=booking_id)
    return render(request, 'reserve/success.html', {'booking': booking})


# ── Blocked Dates Management ──────────────────────────────────────────────────

@staff_required
def panel_blocked_dates(request):
    """View and manage blocked dates"""
    from datetime import date, timedelta

    # Handle POST — quick block from calendar modal
    if request.method == 'POST':
        try:
            date_str = request.POST.get('date')
            room_id  = request.POST.get('room_id') or None
            reason   = request.POST.get('reason', 'maintenance')
            notes    = request.POST.get('notes', '')

            # Parse string to date object
            from datetime import datetime as dt
            parsed_date = dt.strptime(date_str, '%Y-%m-%d').date()

            blocked = BlockedDate(
                date=parsed_date,
                room_id=room_id,
                reason=reason,
                notes=notes,
                created_by=request.user,
            )
            blocked.save()
            label = blocked.room.name if blocked.room else "Entire Resort"
            messages.success(request, f'✓ {label} blocked on {blocked.date.strftime("%b %d, %Y")}')
        except Exception as e:
            messages.error(request, f'Error: {e}')
        return redirect('/panel/blocked-dates/')

    # GET — render the page
    today = date.today()
    year  = int(request.GET.get('year',  today.year))
    month = int(request.GET.get('month', today.month))
    
    # Build month date range
    first_day = date(year, month, 1)
    if month == 12:
        last_day = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        last_day = date(year, month + 1, 1) - timedelta(days=1)
    
    # Prev / next month
    prev_month = (first_day - timedelta(days=1)).replace(day=1)
    next_month = (last_day + timedelta(days=1)).replace(day=1)
    
    # Get filter parameters
    filter_room = request.GET.get('room_id', '')
    filter_reason = request.GET.get('reason', '')
    
    # Base queryset
    blocked_dates = BlockedDate.objects.select_related('room', 'created_by').order_by('date')
    
    # Apply filters
    if filter_room:
        blocked_dates = blocked_dates.filter(room_id=filter_room)
    if filter_reason:
        blocked_dates = blocked_dates.filter(reason=filter_reason)
    
    # Separate upcoming and past
    upcoming = blocked_dates.filter(date__gte=today)
    past = blocked_dates.filter(date__lt=today)
    
    # Get blocked dates for calendar month
    month_blocked = BlockedDate.objects.filter(
        date__gte=first_day,
        date__lte=last_day
    ).select_related('room')
    
    # Build blocked dates dict for calendar
    blocked_dict = {}
    for bd in month_blocked:
        date_str = str(bd.date)
        if date_str not in blocked_dict:
            blocked_dict[date_str] = []
        blocked_dict[date_str].append(bd)
    
    # Build calendar weeks
    weeks = []
    week = []
    pad = first_day.weekday()  # Mon start
    for _ in range(pad):
        week.append(None)
    current = first_day
    while current <= last_day:
        day_info = {
            'date': current,
            'blocked': blocked_dict.get(str(current), []),
        }
        week.append(day_info)
        if len(week) == 7:
            weeks.append(week)
            week = []
        current += timedelta(days=1)
    if week:
        while len(week) < 7:
            week.append(None)
        weeks.append(week)
    
    # Get all rooms for filter
    rooms = Room.objects.all().order_by('name')
    
    context = {
        'section': 'blocked_dates',
        'upcoming': upcoming,
        'past': past,
        'rooms': rooms,
        'filter_room': filter_room,
        'filter_reason': filter_reason,
        'reason_choices': BlockedDate.REASON_CHOICES,
        'weeks': weeks,
        'today': today,
        'year': year,
        'month': month,
        'month_name': first_day.strftime('%B %Y'),
        'prev_year': prev_month.year,
        'prev_month': prev_month.month,
        'next_year': next_month.year,
        'next_month': next_month.month,
    }
    return render(request, 'panel/blocked_dates.html', context)


@staff_required
@staff_required
def panel_blocked_date_delete(request, blocked_id):
    """Delete a blocked date"""
    blocked = get_object_or_404(BlockedDate, id=blocked_id)
    if request.method == 'POST':
        room_name = blocked.room.name if blocked.room else "All Facilities"
        date_str = blocked.date.strftime("%b %d, %Y")
        blocked.delete()
        messages.success(request, f'✓ Unblocked {room_name} on {date_str}')
    return redirect('/panel/blocked-dates/')



# ── Public API: Check Availability ────────────────────────────────────────────

def check_availability(request):
    """Public API to check facility availability for a specific date"""
    from datetime import datetime
    from django.db.models import Count
    
    date_str = request.GET.get('date')
    if not date_str:
        return JsonResponse({'error': 'Date parameter required'}, status=400)
    
    try:
        check_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'error': 'Invalid date format'}, status=400)
    
    # Check if all facilities are blocked
    all_blocked = BlockedDate.objects.filter(
        date=check_date,
        room__isnull=True
    ).first()
    
    if all_blocked:
        return JsonResponse({
            'date': date_str,
            'is_blocked_all': True,
            'blocked_reason': all_blocked.notes or f'{all_blocked.get_reason_display()} - Resort closed',
            'facilities': []
        })
    
    # Get all available rooms
    rooms = Room.objects.filter(is_available=True).order_by('room_type', 'name')
    
    # Optional filters
    room_type = request.GET.get('room_type', '')
    guests = request.GET.get('guests', '')
    
    if room_type:
        rooms = rooms.filter(room_type=room_type)
    if guests:
        try:
            guests_int = int(guests)
            rooms = rooms.filter(capacity__gte=guests_int)
        except ValueError:
            pass
    
    # Get blocked facilities for this date
    blocked_rooms = BlockedDate.objects.filter(
        date=check_date,
        room__isnull=False
    ).values_list('room_id', flat=True)
    
    # Get bookings for this date
    bookings = Booking.objects.filter(
        check_in__lte=check_date,
        check_out__gt=check_date,
        status__in=['pending', 'confirmed']
    ).values('room_id').annotate(count=Count('id'))
    
    booking_counts = {b['room_id']: b['count'] for b in bookings}
    
    # Build facility availability data
    facilities = []
    for room in rooms:
        booked_count = booking_counts.get(room.id, 0)
        available_count = room.total_units - booked_count
        is_blocked = room.id in blocked_rooms
        
        # Get blocked reason if blocked
        blocked_reason = None
        if is_blocked:
            blocked = BlockedDate.objects.filter(
                date=check_date,
                room_id=room.id
            ).first()
            if blocked:
                blocked_reason = blocked.notes or blocked.get_reason_display()
        
        # Only include if not fully blocked or has availability
        if not is_blocked or available_count > 0:
            facilities.append({
                'id': room.id,
                'name': room.name,
                'type': room.get_room_type_display(),
                'capacity': room.capacity,
                'total': room.total_units,
                'booked': booked_count,
                'available': 0 if is_blocked else available_count,
                'price': float(room.get_discounted_price()),
                'is_blocked': is_blocked,
                'blocked_reason': blocked_reason,
            })
    
    return JsonResponse({
        'date': date_str,
        'is_blocked_all': False,
        'facilities': facilities
    })


def availability_calendar(request):
    """Public calendar showing month-view availability with per-facility breakdown"""
    from datetime import date, timedelta

    today = date.today()
    year  = int(request.GET.get('year',  today.year))
    month = int(request.GET.get('month', today.month))

    if month < 1:  month = 12; year -= 1
    if month > 12: month = 1;  year += 1

    first_day = date(year, month, 1)
    if month == 12:
        last_day = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        last_day = date(year, month + 1, 1) - timedelta(days=1)

    prev = (first_day - timedelta(days=1)).replace(day=1)
    nxt  = (last_day  + timedelta(days=1)).replace(day=1)

    # All active rooms
    rooms = Room.objects.filter(is_available=True).order_by('room_type', 'name')

    # Bookings overlapping this month — include room info
    bookings = Booking.objects.filter(
        status__in=['pending', 'confirmed'],
        check_in__lte=last_day,
        check_out__gt=first_day,
    ).values('check_in', 'check_out', 'room_id')

    # Blocked dates (all-resort)
    blocked_all = set(
        BlockedDate.objects.filter(
            date__gte=first_day,
            date__lte=last_day,
            room__isnull=True,
        ).values_list('date', flat=True)
    )

    # Build per-day, per-room booking counts
    # day_room_counts[date][room_id] = count
    day_room_counts = {}
    for b in bookings:
        d = b['check_in']
        while d < b['check_out']:
            if first_day <= d <= last_day:
                if d not in day_room_counts:
                    day_room_counts[d] = {}
                day_room_counts[d][b['room_id']] = day_room_counts[d].get(b['room_id'], 0) + 1
            d += timedelta(days=1)

    total_rooms = rooms.count()

    # Build room lookup for JS
    room_list = [
        {
            'id': r.id,
            'name': r.name,
            'type': r.get_room_type_display(),
            'total': r.total_units,
            'price': float(r.get_discounted_price()),
            'capacity': r.capacity,
        }
        for r in rooms
    ]

    # Build calendar weeks
    weeks = []
    week  = [None] * first_day.weekday()
    d = first_day
    while d <= last_day:
        blocked = d in blocked_all
        room_counts = day_room_counts.get(d, {})
        total_booked = sum(room_counts.values())

        if blocked:
            status = 'blocked'
        elif d < today:
            status = 'past'
        elif total_booked == 0:
            status = 'available'
        elif total_rooms > 0 and total_booked >= total_rooms:
            status = 'full'
        else:
            status = 'partial'

        # Per-room availability for this day
        facilities = []
        for r in rooms:
            booked = room_counts.get(r.id, 0)
            avail  = max(r.total_units - booked, 0)
            facilities.append({
                'id': r.id,
                'name': r.name,
                'type': r.get_room_type_display(),
                'total': r.total_units,
                'booked': booked,
                'available': avail,
                'price': float(r.get_discounted_price()),
                'capacity': r.capacity,
            })

        week.append({
            'date': d,
            'status': status,
            'booked': total_booked,
            'facilities': facilities,
        })
        if len(week) == 7:
            weeks.append(week)
            week = []
        d += timedelta(days=1)

    if week:
        while len(week) < 7:
            week.append(None)
        weeks.append(week)

    import json as _json
    # Build day data for JS modal
    day_data = {}
    for week in weeks:
        for cell in week:
            if cell:
                day_data[str(cell['date'])] = {
                    'status': cell['status'],
                    'facilities': cell['facilities'],
                    'blocked': cell['status'] == 'blocked',
                }

    return render(request, 'availability_calendar.html', {
        'weeks': weeks,
        'today': today,
        'year': year,
        'month': month,
        'month_name': first_day.strftime('%B %Y'),
        'prev_year': prev.year,
        'prev_month': prev.month,
        'next_year': nxt.year,
        'next_month': nxt.month,
        'day_data_json': _json.dumps(day_data),
    })


# ── PayMongo / GCash Payment ──────────────────────────────────────────────────

def payment_checkout(request, booking_id):
    """Create a PayMongo Checkout Session and redirect to payment page"""
    import urllib.request
    import urllib.error
    import base64
    from django.conf import settings

    print("=" * 60)
    print(f"PAYMENT CHECKOUT - Booking #{booking_id}")
    print("=" * 60)

    booking = get_object_or_404(Booking, id=booking_id)
    print(f"✓ Booking found: {booking.guest_name} - {booking.room.name}")
    print(f"  Total Amount: ₱{booking.total_price}")

    # Permission check (allow if not logged in but email matches, or if staff)
    if request.user.is_authenticated:
        if not request.user.is_staff and booking.guest_email != request.user.email:
            print("❌ Permission denied")
            messages.error(request, 'Permission denied.')
            return redirect('/dashboard/')

    # Already paid
    if booking.payment_status == 'paid':
        print("⚠️ Booking already paid")
        messages.info(request, 'This booking is already paid.')
        return redirect(f'/reserve/success/{booking.id}/')

    secret_key = settings.PAYMONGO_SECRET_KEY
    print(f"✓ PayMongo Secret Key: {secret_key[:15]}..." if secret_key else "❌ No secret key")
    
    # Check if PayMongo is configured
    if not secret_key or secret_key == '':
        print("❌ PayMongo not configured")
        messages.error(request, 'Online payment is not configured. Please contact the resort to arrange payment.')
        return redirect(f'/booking/{booking_id}/')
    
    # Get payment amount percentage from session (set during booking confirmation)
    payment_percentage = request.session.get(f'payment_amount_{booking_id}', 100)
    
    # Calculate payment amount based on percentage
    # Convert Decimal to float for calculation
    total_price_float = float(booking.total_price)
    
    if payment_percentage == 30:
        payment_amount = total_price_float * 0.30
        payment_label = "Reservation Fee (30%)"
        payment_description = f"Booking #{booking.id} - Total: ₱{total_price_float:.2f}, Reservation: ₱{payment_amount:.2f}"
    else:
        payment_amount = total_price_float
        payment_label = "Full Payment"
        payment_description = f"Booking #{booking.id} - Full Payment: ₱{payment_amount:.2f}"
    
    amount_centavos = int(payment_amount * 100)  # PayMongo uses centavos
    print(f"✓ Payment Type: {payment_label}")
    print(f"✓ Payment Amount: ₱{payment_amount:.2f}")
    print(f"✓ Amount in centavos: {amount_centavos}")

    # Build absolute URLs for success/cancel callbacks
    base_url = request.build_absolute_uri('/').rstrip('/')
    success_url = f"{base_url}/payment/success/{booking_id}/"
    cancel_url  = f"{base_url}/payment/cancel/{booking_id}/"
    
    print(f"✓ Success URL: {success_url}")
    print(f"✓ Cancel URL: {cancel_url}")

    payload = json.dumps({
        "data": {
            "attributes": {
                "billing": {
                    "name":  booking.guest_name,
                    "email": booking.guest_email,
                    "phone": booking.guest_phone,
                },
                "line_items": [{
                    "currency": "PHP",
                    "amount":   amount_centavos,
                    "name":     f"{booking.room.name} - {payment_label}",
                    "description": payment_description,
                    "quantity": 1,
                }],
                "payment_method_types": ["gcash", "card"],
                "success_url": success_url,
                "cancel_url":  cancel_url,
                "description": f"House of Marley Resort - Booking #{booking.id} - 30% Reservation Fee",
                "metadata": {
                    "booking_id": str(booking.id),
                },
            }
        }
    })
    
    print(f"\n📤 PayMongo Request Payload:")
    print(json.dumps(json.loads(payload), indent=2))

    credentials = base64.b64encode(f"{secret_key}:".encode()).decode()
    req = urllib.request.Request(
        "https://api.paymongo.com/v1/checkout_sessions",
        data=payload.encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Basic {credentials}",
        },
        method="POST",
    )

    print(f"\n🌐 Sending request to PayMongo API...")

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            response_data = resp.read().decode()
            data = json.loads(response_data)
            
        print(f"✅ PayMongo API Success!")
        print(f"📥 Response:")
        print(json.dumps(data, indent=2)[:500] + "...")
        
        session = data["data"]
        checkout_url = session["attributes"]["checkout_url"]
        session_id   = session["id"]

        print(f"\n✓ Session ID: {session_id}")
        print(f"✓ Checkout URL: {checkout_url}")

        # Save payment record
        payment = Payment.objects.create(
            booking=booking,
            paymongo_session_id=session_id,
            amount=booking.total_price,
            status='pending',
            checkout_url=checkout_url,
        )
        print(f"✓ Payment record #{payment.id} created")

        print("=" * 60)
        print("✅ Redirecting to payment page...")
        print("=" * 60)

        # Show processing page then redirect
        return render(request, 'payment_processing.html', {
            'booking': booking,
            'checkout_url': checkout_url,
        })

    except urllib.error.HTTPError as e:
        print(f"\n❌ PayMongo API HTTP Error: {e.code}")
        error_body = e.read().decode()
        print(f"📥 Error Response Body:")
        print(error_body)
        
        try:
            error_data = json.loads(error_body)
            error_msg = error_data.get('errors', [{}])[0].get('detail', str(e))
            print(f"❌ Error Detail: {error_msg}")
        except:
            error_msg = f"HTTP Error {e.code}: {str(e)}"
        
        print("=" * 60)
        messages.error(request, f'Payment setup failed: {error_msg}')
        return render(request, 'payment_processing.html', {
            'booking': booking,
            'booking_id': booking_id,
            'error': error_msg,
        })
    
    except urllib.error.URLError as e:
        print(f"\n❌ Network Error: {e.reason}")
        error_msg = f"Network error: {e.reason}. Please check your internet connection."
        print("=" * 60)
        messages.error(request, f'Payment setup failed: {error_msg}')
        return render(request, 'payment_processing.html', {
            'booking': booking,
            'booking_id': booking_id,
            'error': error_msg,
        })
    
    except Exception as e:
        print(f"\n❌ Unexpected Error: {type(e).__name__}")
        print(f"   {str(e)}")
        import traceback
        traceback.print_exc()
        print("=" * 60)
        
        messages.error(request, f'Payment setup failed: {e}')
        return render(request, 'payment_processing.html', {
            'booking': booking,
            'booking_id': booking_id,
            'error': str(e),
        })


def payment_success(request, booking_id):
    """Called after successful PayMongo payment — auto-confirm and redirect to pass"""
    booking = get_object_or_404(Booking, id=booking_id)

    # Mark payment as paid
    booking.payment_status = 'paid'

    # Auto-confirm the booking
    booking.status = 'confirmed'
    booking.save()

    # Update payment record
    Payment.objects.filter(booking=booking, status='pending').update(status='paid')

    # Generate confirmation code + QR data if not already done
    if not booking.confirmation_code:
        booking.generate_confirmation_code()
    if not booking.qr_code_data:
        booking.generate_qr_data()

    # Redirect straight to the booking pass
    return redirect(f'/booking/{booking.id}/pass/')


def payment_cancel(request, booking_id):
    """Called when user cancels payment"""
    booking = get_object_or_404(Booking, id=booking_id)
    Payment.objects.filter(booking=booking, status='pending').update(status='failed')
    messages.warning(request, 'Payment was cancelled.')
    return redirect(f'/reserve/success/{booking_id}/')



# ── Chat API ──────────────────────────────────────────────────────────────────
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json

@csrf_exempt
def chat_send_message(request):
    """API endpoint to send a message from visitor"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            session_id = data.get('session_id')
            message = data.get('message', '').strip()
            is_from_admin = data.get('is_from_admin', False)
            
            if not session_id or not message:
                return JsonResponse({'success': False, 'error': 'Missing data'})
            
            # Get or create conversation
            conversation, created = ChatConversation.objects.get_or_create(
                session_id=session_id,
                defaults={'visitor_name': 'Guest'}
            )
            
            # Create message
            ChatMessage.objects.create(
                conversation=conversation,
                message=message,
                is_from_admin=is_from_admin
            )
            
            # Update conversation timestamp
            conversation.last_message_at = timezone.now()
            conversation.save()
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid method'})


def chat_get_messages(request):
    """API endpoint to get all messages for a session"""
    session_id = request.GET.get('session_id')
    
    if not session_id:
        return JsonResponse({'messages': []})
    
    try:
        conversation = ChatConversation.objects.get(session_id=session_id)
        messages = conversation.messages.all().order_by('created_at')
        
        message_list = [{
            'id': msg.id,
            'message': msg.message,
            'is_from_admin': msg.is_from_admin,
            'created_at': msg.created_at.isoformat()
        } for msg in messages]
        
        return JsonResponse({'messages': message_list})
    except ChatConversation.DoesNotExist:
        return JsonResponse({'messages': []})


def chat_poll_messages(request):
    """API endpoint to poll for new messages"""
    session_id = request.GET.get('session_id')
    last_message_id = request.GET.get('last_id', 0)
    
    if not session_id:
        return JsonResponse({'new_messages': [], 'unread_count': 0})
    
    try:
        conversation = ChatConversation.objects.get(session_id=session_id)
        
        # Get new messages since last poll
        new_messages = conversation.messages.filter(
            id__gt=last_message_id,
            is_from_admin=True
        ).order_by('created_at')
        
        message_list = [{
            'id': msg.id,
            'message': msg.message,
            'is_from_admin': msg.is_from_admin,
            'created_at': msg.created_at.isoformat()
        } for msg in new_messages]
        
        # Get unread count
        unread_count = conversation.messages.filter(
            is_from_admin=True,
            is_read=False
        ).count()
        
        return JsonResponse({
            'new_messages': message_list,
            'unread_count': unread_count
        })
    except ChatConversation.DoesNotExist:
        return JsonResponse({'new_messages': [], 'unread_count': 0})


@csrf_exempt
def chat_mark_read(request):
    """API endpoint to mark messages as read"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            session_id = data.get('session_id')
            
            if not session_id:
                return JsonResponse({'success': False})
            
            conversation = ChatConversation.objects.get(session_id=session_id)
            conversation.messages.filter(
                is_from_admin=True,
                is_read=False
            ).update(is_read=True)
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False})


@staff_required
@csrf_exempt
def admin_chat_send(request):
    """API endpoint for admin to send a message"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            conversation_id = data.get('conversation_id')
            message = data.get('message', '').strip()
            
            if not conversation_id or not message:
                return JsonResponse({'success': False, 'error': 'Missing data'})
            
            conversation = ChatConversation.objects.get(id=conversation_id)
            
            # Create admin message
            ChatMessage.objects.create(
                conversation=conversation,
                message=message,
                is_from_admin=True,
                admin_user=request.user,
                is_read=True
            )
            
            # Update conversation timestamp
            conversation.last_message_at = timezone.now()
            conversation.save()
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid method'})



@staff_required
def panel_chats(request):
    """View all chat conversations"""
    from django.db.models import Q
    
    chats = ChatConversation.objects.all().order_by('-last_message_at')
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        chats = chats.filter(status=status_filter)
    
    # Search
    search = request.GET.get('q', '').strip()
    if search:
        chats = chats.filter(
            Q(visitor_name__icontains=search) |
            Q(visitor_email__icontains=search)
        )
    
    context = {
        'section': 'chats',
        'chats': chats,
        'status_filter': status_filter,
        'search': search,
        'today': date.today(),
    }
    return render(request, 'panel/chats.html', context)


@staff_required
def panel_chat_detail(request, chat_id):
    """View and reply to a specific chat conversation"""
    chat = get_object_or_404(ChatConversation, id=chat_id)
    
    # Mark messages as read
    chat.messages.filter(is_from_admin=False, is_read=False).update(is_read=True)
    
    context = {
        'section': 'chats',
        'chat': chat,
        'messages': chat.messages.all().order_by('created_at'),
        'today': date.today(),
    }
    return render(request, 'panel/chat_detail.html', context)


@staff_required
def panel_chat_toggle_status(request, chat_id):
    """Toggle chat conversation status between open and closed"""
    if request.method == 'POST':
        chat = get_object_or_404(ChatConversation, id=chat_id)
        chat.status = 'closed' if chat.status == 'open' else 'open'
        chat.save()
        messages.success(request, f'Chat marked as {chat.status}.')
    return redirect(f'/panel/chats/{chat_id}/')
