from datetime import date

def user_context(request):
    context = {}
    if request.user.is_authenticated:
        context['user_display_name'] = request.user.first_name or request.user.username
        context['user_type'] = 'Admin' if request.user.is_staff else 'Customer'
        from .models import Booking, ChatConversation
        if request.user.is_staff:
            context['pending_count'] = Booking.objects.filter(status='pending').count()
            # Add unread chat count for admin sidebar badge
            context['total_unread_chats'] = sum(
                chat.get_unread_count() 
                for chat in ChatConversation.objects.filter(status='open')
            )
        else:
            context['user_booking_count'] = Booking.objects.filter(guest_email=request.user.email).count()
    context['today'] = date.today()
    return context