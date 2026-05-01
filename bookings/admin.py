from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import Room, Booking, BlockedDate, Guest, Payment, SiteSettings, ChatConversation, ChatMessage

# Unregister default User admin first, then re-register with enhancements
admin.site.unregister(User)

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'full_name', 'user_type', 'is_active', 'date_joined']
    list_filter = ['is_staff', 'is_superuser', 'is_active', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    fieldsets = (
        ('Login Information', {
            'fields': ('username', 'password')
        }),
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'email')
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'classes': ('collapse',)
        }),
        ('Important Dates', {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)
        }),
    )
    
    def full_name(self, obj):
        """Display full name"""
        full = f"{obj.first_name} {obj.last_name}".strip()
        return full if full else '(No name)'
    full_name.short_description = 'Full Name'
    
    def user_type(self, obj):
        """Display user type with color"""
        if obj.is_superuser:
            return format_html('<span style="background-color: #f44336; color: white; padding: 3px 8px; border-radius: 3px;">Superuser</span>')
        elif obj.is_staff:
            return format_html('<span style="background-color: #ff9800; color: white; padding: 3px 8px; border-radius: 3px;">Staff</span>')
        else:
            return format_html('<span style="background-color: #2196f3; color: white; padding: 3px 8px; border-radius: 3px;">Customer</span>')
    user_type.short_description = 'Type'


@admin.register(Guest)
class GuestAdmin(admin.ModelAdmin):
    list_display = ['guest_name', 'contact_info', 'stats_display', 'vip_badge', 'last_visit', 'created_at']
    list_filter = ['is_vip', 'created_at', 'last_visit']
    search_fields = ['first_name', 'last_name', 'email', 'phone']
    readonly_fields = ['total_bookings', 'total_spent', 'last_visit', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'email', 'phone', 'address')
        }),
        ('Guest Status', {
            'fields': ('is_vip', 'notes')
        }),
        ('Statistics', {
            'fields': ('total_bookings', 'total_spent', 'last_visit'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def guest_name(self, obj):
        """Display full guest name"""
        return format_html('<strong>{}</strong>', obj.get_full_name())
    guest_name.short_description = 'Guest Name'
    
    def contact_info(self, obj):
        """Display contact information"""
        return format_html(
            '<small>{}<br/>{}</small>',
            obj.email,
            obj.phone
        )
    contact_info.short_description = 'Contact'
    
    def stats_display(self, obj):
        """Display guest statistics"""
        return format_html(
            '<strong>{}</strong> bookings<br/>'
            '<small style="color: green;">₱{:,.2f} spent</small>',
            obj.total_bookings,
            obj.total_spent
        )
    stats_display.short_description = 'Statistics'
    
    def vip_badge(self, obj):
        """Display VIP badge"""
        if obj.is_vip:
            return format_html(
                '<span style="background-color: #ffd700; color: #000; padding: 4px 10px; border-radius: 12px; font-weight: bold;">⭐ VIP</span>'
            )
        return '-'
    vip_badge.short_description = 'Status'
    
    actions = ['mark_as_vip', 'remove_vip_status']
    
    def mark_as_vip(self, request, queryset):
        """Mark selected guests as VIP"""
        updated = queryset.update(is_vip=True)
        self.message_user(request, f'{updated} guest(s) marked as VIP.')
    mark_as_vip.short_description = 'Mark as VIP'
    
    def remove_vip_status(self, request, queryset):
        """Remove VIP status from selected guests"""
        updated = queryset.update(is_vip=False)
        self.message_user(request, f'VIP status removed from {updated} guest(s).')
    remove_vip_status.short_description = 'Remove VIP Status'


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['name', 'room_type', 'price_display', 'capacity', 'availability_status', 'discount_status']
    list_filter = ['room_type', 'is_available', 'discount_active']
    search_fields = ['name', 'description']
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'room_type', 'description', 'capacity')
        }),
        ('Pricing', {
            'fields': ('price_per_night', 'discount_active', 'discount_percent'),
            'description': 'Manage room pricing and discounts'
        }),
        ('Details', {
            'fields': ('amenities', 'image', 'is_available', 'total_units')
        }),
    )
    
    def price_display(self, obj):
        """Display price with discount info"""
        if obj.discount_active and obj.discount_percent > 0:
            discounted = obj.get_discounted_price()
            return format_html(
                '<span style="color: red; text-decoration: line-through;">Php {}</span> '
                '<span style="color: green; font-weight: bold;">Php {} (-{}%)</span>',
                obj.price_per_night,
                discounted,
                obj.discount_percent
            )
        return f'Php {obj.price_per_night}'
    price_display.short_description = 'Price'
    
    def availability_status(self, obj):
        """Display availability status with color"""
        if obj.is_available:
            return format_html('<span style="color: green; font-weight: bold;">✓ Available</span>')
        return format_html('<span style="color: red; font-weight: bold;">✗ Unavailable</span>')
    availability_status.short_description = 'Status'
    
    def discount_status(self, obj):
        """Display discount status"""
        if obj.discount_active and obj.discount_percent > 0:
            return format_html(
                '<span style="background-color: #ff9800; color: white; padding: 3px 8px; border-radius: 3px;">'
                '{}% OFF</span>',
                obj.discount_percent
            )
        return '-'
    discount_status.short_description = 'Discount'


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_id', 'guest_info', 'room_info', 'dates_info', 'price_info', 'tags_display', 'payment_badge', 'status_badge']
    list_filter = ['status', 'payment_status', 'booking_source', 'check_in', 'room__room_type']
    search_fields = ['guest_name', 'guest_email', 'guest_phone', 'guest__first_name', 'guest__last_name']
    date_hierarchy = 'check_in'
    readonly_fields = ['created_at', 'updated_at', 'original_price', 'guest']
    
    fieldsets = (
        ('Guest Information', {
            'fields': ('guest', 'guest_name', 'guest_email', 'guest_phone')
        }),
        ('Booking Details', {
            'fields': ('room', 'check_in', 'check_out', 'guests', 'special_requests')
        }),
        ('Categorization', {
            'fields': ('tags', 'booking_source'),
            'description': 'Tag and categorize this booking'
        }),
        ('Payment', {
            'fields': ('payment_status', 'deposit_amount', 'original_price', 'total_price', 'admin_discount'),
            'description': 'Manage payment and pricing'
        }),
        ('Admin Management', {
            'fields': ('status', 'admin_notes'),
            'description': 'Update booking status and add notes'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def booking_id(self, obj):
        """Display booking ID"""
        return format_html('<strong>#{}</strong>', obj.id)
    booking_id.short_description = 'ID'
    
    def guest_info(self, obj):
        """Display guest information with VIP badge"""
        vip_badge = ''
        if obj.guest and obj.guest.is_vip:
            vip_badge = '<span style="background-color: #ffd700; color: #000; padding: 2px 6px; border-radius: 8px; font-size: 0.7em; margin-left: 4px;">⭐ VIP</span>'
        
        return format_html(
            '<strong>{}</strong>{}<br/>'
            '<small style="color: #666;">{}<br/>{}</small>',
            obj.guest_name,
            vip_badge,
            obj.guest_email,
            obj.guest_phone
        )
    guest_info.short_description = 'Guest'
    
    def room_info(self, obj):
        """Display room information"""
        return format_html(
            '<strong>{}</strong><br/>'
            '<small style="color: #666;">{}</small>',
            obj.room.name,
            obj.room.get_room_type_display()
        )
    room_info.short_description = 'Room'
    
    def dates_info(self, obj):
        """Display check-in and check-out dates"""
        nights = (obj.check_out - obj.check_in).days
        return format_html(
            '<strong>{}</strong> → <strong>{}</strong><br/>'
            '<small style="color: #666;">{} nights</small>',
            obj.check_in.strftime('%b %d'),
            obj.check_out.strftime('%b %d'),
            nights
        )
    dates_info.short_description = 'Dates'
    
    def price_info(self, obj):
        """Display pricing information"""
        if obj.admin_discount > 0:
            final_price = obj.total_price - obj.admin_discount
            return format_html(
                '<span style="color: red; text-decoration: line-through;">₱{}</span><br/>'
                '<span style="color: green; font-weight: bold;">₱{}</span>',
                f'{obj.total_price:,.0f}',
                f'{final_price:,.0f}'
            )
        return format_html('<strong>₱{}</strong>', f'{obj.total_price:,.0f}')
    price_info.short_description = 'Price'
    
    def tags_display(self, obj):
        """Display tags as badges"""
        if not obj.tags:
            return '-'
        
        tag_colors = {
            'walk-in': '#9c27b0',
            'online': '#2196f3',
            'phone': '#ff9800',
            'repeat': '#4caf50',
            'vip': '#ffd700',
            'group': '#00bcd4',
            'corporate': '#607d8b',
            'special': '#e91e63',
        }
        
        tags = obj.get_tags_list()
        badges = []
        for tag in tags:
            color = tag_colors.get(tag, '#999')
            text_color = '#000' if tag == 'vip' else '#fff'
            badges.append(
                f'<span style="background-color: {color}; color: {text_color}; padding: 2px 6px; border-radius: 8px; font-size: 0.7em; margin: 2px; display: inline-block;">{tag.upper()}</span>'
            )
        return format_html(''.join(badges))
    tags_display.short_description = 'Tags'
    
    def payment_badge(self, obj):
        """Display payment status badge"""
        colors = {
            'unpaid': '#f44336',
            'partial': '#ff9800',
            'paid': '#4caf50',
            'refunded': '#9c27b0'
        }
        color = colors.get(obj.payment_status, '#999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 4px 8px; border-radius: 12px; font-size: 0.75em; font-weight: bold;">'
            '{}</span>',
            color,
            obj.get_payment_status_display()
        )
    payment_badge.short_description = 'Payment'
    
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'pending': '#ff9800',
            'confirmed': '#4caf50',
            'cancelled': '#f44336',
            'completed': '#2196f3'
        }
        color = colors.get(obj.status, '#999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 4px 8px; border-radius: 12px; font-size: 0.75em; font-weight: bold;">'
            '{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def original_price(self, obj):
        """Display original price (read-only)"""
        return f'₱{obj.total_price:,.2f}'
    original_price.short_description = 'Original Price'
    
    actions = ['mark_confirmed', 'mark_cancelled', 'mark_completed', 'mark_paid']
    
    def mark_confirmed(self, request, queryset):
        """Bulk action to mark bookings as confirmed"""
        updated = queryset.update(status='confirmed')
        self.message_user(request, f'{updated} booking(s) marked as confirmed.')
    mark_confirmed.short_description = 'Mark as Confirmed'
    
    def mark_cancelled(self, request, queryset):
        """Bulk action to mark bookings as cancelled"""
        updated = queryset.update(status='cancelled')
        self.message_user(request, f'{updated} booking(s) marked as cancelled.')
    mark_cancelled.short_description = 'Mark as Cancelled'
    
    def mark_completed(self, request, queryset):
        """Bulk action to mark bookings as completed"""
        updated = queryset.update(status='completed')
        self.message_user(request, f'{updated} booking(s) marked as completed.')
    mark_completed.short_description = 'Mark as Completed'
    
    def mark_paid(self, request, queryset):
        """Bulk action to mark bookings as paid"""
        updated = queryset.update(payment_status='paid')
        self.message_user(request, f'{updated} booking(s) marked as paid.')
    mark_paid.short_description = 'Mark as Paid'


@admin.register(BlockedDate)
class BlockedDateAdmin(admin.ModelAdmin):
    list_display = ['date', 'room_display', 'reason_badge', 'notes_preview', 'created_info']
    list_filter = ['reason', 'date', 'room']
    search_fields = ['notes', 'room__name']
    date_hierarchy = 'date'
    readonly_fields = ['created_by', 'created_at']
    
    fieldsets = (
        ('Block Information', {
            'fields': ('date', 'room', 'reason', 'notes')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def room_display(self, obj):
        """Display room or 'All Facilities'"""
        if obj.room:
            return format_html('<strong>{}</strong>', obj.room.name)
        return format_html('<span style="color: #f44336; font-weight: bold;">🚫 All Facilities</span>')
    room_display.short_description = 'Facility'
    
    def reason_badge(self, obj):
        """Display reason with color coding"""
        colors = {
            'maintenance': '#ff9800',
            'cleaning': '#2196f3',
            'renovation': '#9c27b0',
            'private_event': '#4caf50',
            'holiday': '#f44336',
            'other': '#607d8b'
        }
        color = colors.get(obj.reason, '#999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 4px 10px; border-radius: 12px; font-size: 0.85em; font-weight: bold;">'
            '{}</span>',
            color,
            obj.get_reason_display()
        )
    reason_badge.short_description = 'Reason'
    
    def notes_preview(self, obj):
        """Display notes preview"""
        if obj.notes:
            preview = obj.notes[:50] + '...' if len(obj.notes) > 50 else obj.notes
            return format_html('<small style="color: #666;">{}</small>', preview)
        return format_html('<small style="color: #ccc;">No notes</small>')
    notes_preview.short_description = 'Notes'
    
    def created_info(self, obj):
        """Display creation info"""
        if obj.created_by:
            return format_html(
                '<small>{}<br/>{}</small>',
                obj.created_by.username,
                obj.created_at.strftime('%b %d, %Y')
            )
        return format_html('<small>{}</small>', obj.created_at.strftime('%b %d, %Y'))
    created_info.short_description = 'Created'
    
    def save_model(self, request, obj, form, change):
        """Auto-set created_by to current user"""
        if not change:  # Only on creation
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['payment_id', 'booking_link', 'amount_display', 'status_badge', 'payment_method', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['booking__guest_name', 'booking__guest_email', 'paymongo_session_id', 'paymongo_payment_id']
    readonly_fields = ['paymongo_session_id', 'paymongo_payment_id', 'checkout_url', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Payment Information', {
            'fields': ('booking', 'amount', 'status')
        }),
        ('PayMongo Details', {
            'fields': ('paymongo_session_id', 'paymongo_payment_id', 'checkout_url'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def payment_id(self, obj):
        """Display payment ID"""
        return format_html('<strong>#{}</strong>', obj.id)
    payment_id.short_description = 'ID'
    
    def booking_link(self, obj):
        """Display booking link"""
        from django.urls import reverse
        from django.utils.html import format_html
        url = reverse('admin:bookings_booking_change', args=[obj.booking.id])
        return format_html(
            '<a href="{}">Booking #{}</a><br/>'
            '<small style="color: #666;">{}</small>',
            url,
            obj.booking.id,
            obj.booking.guest_name
        )
    booking_link.short_description = 'Booking'
    
    def amount_display(self, obj):
        """Display amount"""
        return format_html('<strong>₱{}</strong>', f'{obj.amount:,.2f}')
    amount_display.short_description = 'Amount'
    
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'pending': '#ff9800',
            'paid': '#4caf50',
            'failed': '#f44336',
            'expired': '#9c27b0'
        }
        color = colors.get(obj.status, '#999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 4px 10px; border-radius: 12px; font-size: 0.85em; font-weight: bold;">'
            '{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def payment_method(self, obj):
        """Display payment method"""
        if obj.paymongo_session_id:
            return format_html(
                '<span style="color: #2196f3; font-weight: bold;">💳 GCash/Card</span>'
            )
        return format_html('<span style="color: #666;">Cash</span>')
    payment_method.short_description = 'Method'
    
    actions = ['mark_as_paid', 'mark_as_failed']
    
    def mark_as_paid(self, request, queryset):
        """Mark payments as paid"""
        updated = queryset.update(status='paid')
        # Also update booking payment status
        for payment in queryset:
            payment.booking.payment_status = 'paid'
            payment.booking.save(update_fields=['payment_status'])
        self.message_user(request, f'{updated} payment(s) marked as paid.')
    mark_as_paid.short_description = 'Mark as Paid'
    
    def mark_as_failed(self, request, queryset):
        """Mark payments as failed"""
        updated = queryset.update(status='failed')
        self.message_user(request, f'{updated} payment(s) marked as failed.')
    mark_as_failed.short_description = 'Mark as Failed'



@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    """Admin interface for site settings with map configuration"""
    
    fieldsets = (
        ('Map Configuration', {
            'fields': ('map_latitude', 'map_longitude', 'map_zoom', 'map_marker_title', 'map_marker_description'),
            'description': 'Configure the location map displayed on the contact page. Use OpenStreetMap to find coordinates.'
        }),
        ('Contact Information', {
            'fields': ('contact_phone', 'contact_email', 'contact_address')
        }),
        ('Social Media', {
            'fields': ('facebook_url', 'instagram_url'),
            'classes': ('collapse',)
        }),
    )
    
    def has_add_permission(self, request):
        """Prevent adding more than one settings instance"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of settings"""
        return False
    
    class Media:
        css = {
            'all': ('https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',)
        }
        js = (
            'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
        )
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        """Add map preview to the change view"""
        extra_context = extra_context or {}
        extra_context['show_map_preview'] = True
        return super().change_view(request, object_id, form_url, extra_context=extra_context)



@admin.register(ChatConversation)
class ChatConversationAdmin(admin.ModelAdmin):
    """Admin interface for managing chat conversations"""
    list_display = ['conversation_id', 'visitor_info', 'message_count', 'unread_badge', 'status_badge', 'last_message_time']
    list_filter = ['status', 'created_at']
    search_fields = ['visitor_name', 'visitor_email', 'session_id']
    readonly_fields = ['session_id', 'created_at', 'updated_at', 'last_message_at', 'message_preview']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Visitor Information', {
            'fields': ('visitor_name', 'visitor_email', 'session_id')
        }),
        ('Conversation Status', {
            'fields': ('status',)
        }),
        ('Recent Messages', {
            'fields': ('message_preview',),
            'description': 'Recent messages in this conversation'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'last_message_at'),
            'classes': ('collapse',)
        }),
    )
    
    def conversation_id(self, obj):
        """Display conversation ID"""
        return format_html('<strong>#{}</strong>', obj.id)
    conversation_id.short_description = 'ID'
    
    def visitor_info(self, obj):
        """Display visitor information"""
        email_display = f'<br/><small style="color: #666;">{obj.visitor_email}</small>' if obj.visitor_email else ''
        return format_html(
            '<strong>{}</strong>{}',
            obj.visitor_name or 'Anonymous Guest',
            email_display
        )
    visitor_info.short_description = 'Visitor'
    
    def message_count(self, obj):
        """Display message count"""
        count = obj.messages.count()
        return format_html('<strong>{}</strong> message{}', count, 's' if count != 1 else '')
    message_count.short_description = 'Messages'
    
    def unread_badge(self, obj):
        """Display unread message count"""
        unread = obj.get_unread_count()
        if unread > 0:
            return format_html(
                '<span style="background-color: #f44336; color: white; padding: 4px 10px; border-radius: 12px; font-weight: bold;">'
                '{} New</span>',
                unread
            )
        return format_html('<span style="color: #999;">—</span>')
    unread_badge.short_description = 'Unread'
    
    def status_badge(self, obj):
        """Display status badge"""
        colors = {
            'open': '#4caf50',
            'closed': '#9e9e9e'
        }
        color = colors.get(obj.status, '#999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 4px 10px; border-radius: 12px; font-size: 0.85em; font-weight: bold;">'
            '{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def last_message_time(self, obj):
        """Display last message time"""
        from django.utils import timezone
        now = timezone.now()
        diff = now - obj.last_message_at
        
        if diff.days > 0:
            time_str = f'{diff.days} day{"s" if diff.days != 1 else ""} ago'
        elif diff.seconds >= 3600:
            hours = diff.seconds // 3600
            time_str = f'{hours} hour{"s" if hours != 1 else ""} ago'
        elif diff.seconds >= 60:
            minutes = diff.seconds // 60
            time_str = f'{minutes} min ago'
        else:
            time_str = 'Just now'
        
        return format_html('<small style="color: #666;">{}</small>', time_str)
    last_message_time.short_description = 'Last Message'
    
    def message_preview(self, obj):
        """Display recent messages"""
        messages = obj.messages.order_by('-created_at')[:10]
        if not messages:
            return format_html('<p style="color: #999;">No messages yet</p>')
        
        html = '<div style="max-height: 400px; overflow-y: auto; border: 1px solid #ddd; border-radius: 8px; padding: 15px; background: #f9f9f9;">'
        
        for msg in reversed(messages):
            sender_color = '#2196f3' if msg.is_from_admin else '#4caf50'
            sender_name = f"{msg.admin_user.get_full_name() or msg.admin_user.username} (Admin)" if msg.is_from_admin else obj.visitor_name or 'Guest'
            time_str = msg.created_at.strftime('%b %d, %I:%M %p')
            
            html += f'''
                <div style="margin-bottom: 15px; padding: 10px; background: white; border-radius: 8px; border-left: 4px solid {sender_color};">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
                        <strong style="color: {sender_color};">{sender_name}</strong>
                        <small style="color: #999;">{time_str}</small>
                    </div>
                    <div style="color: #333;">{msg.message}</div>
                </div>
            '''
        
        html += '</div>'
        return format_html(html)
    message_preview.short_description = 'Conversation'
    
    actions = ['mark_as_closed', 'mark_as_open']
    
    def mark_as_closed(self, request, queryset):
        """Mark conversations as closed"""
        updated = queryset.update(status='closed')
        self.message_user(request, f'{updated} conversation(s) marked as closed.')
    mark_as_closed.short_description = 'Mark as Closed'
    
    def mark_as_open(self, request, queryset):
        """Mark conversations as open"""
        updated = queryset.update(status='open')
        self.message_user(request, f'{updated} conversation(s) marked as open.')
    mark_as_open.short_description = 'Mark as Open'
    
    class Media:
        css = {
            'all': ('/static/css/admin_chat.css',)
        }
        js = ('/static/js/admin_chat.js',)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    """Admin interface for individual chat messages"""
    list_display = ['message_id', 'conversation_link', 'sender_info', 'message_preview', 'read_status', 'created_at']
    list_filter = ['is_from_admin', 'is_read', 'created_at']
    search_fields = ['message', 'conversation__visitor_name', 'conversation__visitor_email']
    readonly_fields = ['conversation', 'is_from_admin', 'admin_user', 'created_at']
    date_hierarchy = 'created_at'
    
    def message_id(self, obj):
        """Display message ID"""
        return format_html('<strong>#{}</strong>', obj.id)
    message_id.short_description = 'ID'
    
    def conversation_link(self, obj):
        """Display conversation link"""
        from django.urls import reverse
        url = reverse('admin:bookings_chatconversation_change', args=[obj.conversation.id])
        return format_html(
            '<a href="{}">Chat #{}</a>',
            url,
            obj.conversation.id
        )
    conversation_link.short_description = 'Conversation'
    
    def sender_info(self, obj):
        """Display sender information"""
        if obj.is_from_admin:
            name = obj.admin_user.get_full_name() or obj.admin_user.username if obj.admin_user else 'Admin'
            return format_html(
                '<span style="color: #2196f3; font-weight: bold;">👤 {}</span>',
                name
            )
        else:
            return format_html(
                '<span style="color: #4caf50; font-weight: bold;">💬 {}</span>',
                obj.conversation.visitor_name or 'Guest'
            )
    sender_info.short_description = 'Sender'
    
    def message_preview(self, obj):
        """Display message preview"""
        preview = obj.message[:80] + '...' if len(obj.message) > 80 else obj.message
        return format_html('<span style="color: #333;">{}</span>', preview)
    message_preview.short_description = 'Message'
    
    def read_status(self, obj):
        """Display read status"""
        if obj.is_from_admin:
            return format_html('<span style="color: #999;">—</span>')
        
        if obj.is_read:
            return format_html('<span style="color: #4caf50;">✓ Read</span>')
        else:
            return format_html('<span style="color: #f44336; font-weight: bold;">● Unread</span>')
    read_status.short_description = 'Status'
    
    def has_add_permission(self, request):
        """Disable manual message creation"""
        return False
