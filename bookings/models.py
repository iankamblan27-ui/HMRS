from django.db import models
from django.contrib.auth.models import User
from django.core.cache import cache
import uuid
import hashlib


class Guest(models.Model):
    """Centralized guest database for tracking all guests and their history"""
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True, help_text="Internal notes about the guest")
    is_vip = models.BooleanField(default=False, help_text="Mark as VIP guest")
    total_bookings = models.IntegerField(default=0)
    total_spent = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    last_visit = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def update_stats(self):
        """Update guest statistics based on their bookings"""
        bookings = self.bookings.filter(status__in=['confirmed', 'completed'])
        self.total_bookings = bookings.count()
        self.total_spent = sum(b.total_price for b in bookings)
        last_booking = bookings.order_by('-check_out').first()
        if last_booking:
            self.last_visit = last_booking.check_out
        self.save()


class Room(models.Model):
    ROOM_TYPES = [
        ('cottage', 'Cottage'),
        ('big_kubo', 'Big Kubo'),
        ('gazebo', 'Gazebo Area'),
        ('single_room', 'Single Room'),
        ('twin_bed', 'Twin Bed Room'),
        ('family_room', 'Family Room'),
        ('karaoke', 'Karaoke'),
    ]
    
    name = models.CharField(max_length=100)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES)
    description = models.TextField()
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    capacity = models.IntegerField()
    image = models.ImageField(upload_to='rooms/', blank=True, null=True)
    amenities = models.TextField(help_text="Comma-separated amenities")
    is_available = models.BooleanField(default=True)
    total_units = models.PositiveIntegerField(default=1, help_text="Total number of this facility (e.g. 10 cottages)")
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Discount percentage (0-100)")
    discount_active = models.BooleanField(default=False, help_text="Enable/disable discount for this room")
    
    def get_discounted_price(self):
        """Calculate discounted price"""
        if self.discount_active and self.discount_percent > 0:
            discount_amount = self.price_per_night * (self.discount_percent / 100)
            return self.price_per_night - discount_amount
        return self.price_per_night
    
    def __str__(self):
        return f"{self.name} - {self.get_room_type_display()}"


class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]
    
    TAG_CHOICES = [
        ('walk-in', 'Walk-in'),
        ('online', 'Online Booking'),
        ('phone', 'Phone Reservation'),
        ('repeat', 'Repeat Guest'),
        ('vip', 'VIP'),
        ('group', 'Group Booking'),
        ('corporate', 'Corporate'),
        ('special', 'Special Request'),
    ]
    
    SOURCE_CHOICES = [
        ('website', 'Website'),
        ('walk-in', 'Walk-in'),
        ('phone', 'Phone'),
        ('email', 'Email'),
        ('social', 'Social Media'),
        ('referral', 'Referral'),
    ]
    
    PAYMENT_STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('partial', 'Partially Paid'),
        ('paid', 'Fully Paid'),
        ('refunded', 'Refunded'),
    ]
    
    # Guest information
    guest = models.ForeignKey(Guest, on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings')
    guest_name = models.CharField(max_length=100)
    guest_email = models.EmailField()
    guest_phone = models.CharField(max_length=20)
    
    # Booking details
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    check_in = models.DateField()
    check_out = models.DateField()
    guests = models.IntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    special_requests = models.TextField(blank=True)
    
    # Tagging and categorization
    tags = models.CharField(max_length=200, blank=True, help_text="Comma-separated tags", choices=TAG_CHOICES)
    booking_source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='website')
    
    # Payment tracking
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    deposit_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Confirmation and access
    confirmation_code = models.CharField(max_length=20, null=True, blank=True, unique=True, help_text="Unique confirmation code for entry")
    qr_code_data = models.CharField(max_length=500, blank=True, help_text="Data for QR code generation")
    confirmed_at = models.DateTimeField(null=True, blank=True, help_text="When the booking was confirmed")
    checked_in_at = models.DateTimeField(null=True, blank=True, help_text="When guest checked in")
    
    # Admin fields
    admin_notes = models.TextField(blank=True, help_text="Admin notes about this booking")
    admin_discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Additional discount applied by admin")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Booking {self.id} - {self.guest_name}"
    
    def generate_confirmation_code(self):
        """Generate a unique confirmation code"""
        if not self.confirmation_code:
            unique_string = f"{self.id}-{self.guest_email}-{self.created_at}"
            hash_object = hashlib.md5(unique_string.encode())
            self.confirmation_code = f"HOM-{hash_object.hexdigest()[:8].upper()}"
            self.save(update_fields=['confirmation_code'])
        return self.confirmation_code
    
    def generate_qr_data(self):
        """Generate QR code data string"""
        if not self.qr_code_data:
            self.qr_code_data = f"BOOKING:{self.confirmation_code}|NAME:{self.guest_name}|ROOM:{self.room.name}|CHECKIN:{self.check_in}|CHECKOUT:{self.check_out}|GUESTS:{self.guests}"
            self.save(update_fields=['qr_code_data'])
        return self.qr_code_data
    
    def get_tags_list(self):
        """Return tags as a list"""
        if self.tags:
            return [tag.strip() for tag in self.tags.split(',')]
        return []
    
    def add_tag(self, tag):
        """Add a tag to the booking"""
        tags = self.get_tags_list()
        if tag not in tags:
            tags.append(tag)
            self.tags = ','.join(tags)
            self.save()
    
    def remove_tag(self, tag):
        """Remove a tag from the booking"""
        tags = self.get_tags_list()
        if tag in tags:
            tags.remove(tag)
            self.tags = ','.join(tags)
            self.save()
    
    def save(self, *args, **kwargs):
        # Auto-link to guest or create guest record
        if not self.guest and self.guest_email:
            try:
                guest, created = Guest.objects.get_or_create(
                    email=self.guest_email,
                    defaults={
                        'first_name': self.guest_name.split()[0] if self.guest_name else '',
                        'last_name': ' '.join(self.guest_name.split()[1:]) if len(self.guest_name.split()) > 1 else '',
                        'phone': self.guest_phone,
                    }
                )
                self.guest = guest
            except Exception as e:
                print(f"⚠️ Warning: Could not create/link guest: {e}")
                # Continue without guest link
        
        # Generate confirmation code when status changes to confirmed
        if self.status == 'confirmed' and not self.confirmation_code:
            # Will be generated after save since we need the ID
            pass
        
        super().save(*args, **kwargs)
        
        # Generate codes after save (when we have an ID)
        if self.status == 'confirmed':
            if not self.confirmation_code:
                self.generate_confirmation_code()
            if not self.qr_code_data:
                self.generate_qr_data()
            if not self.confirmed_at:
                from django.utils import timezone
                Booking.objects.filter(pk=self.pk).update(confirmed_at=timezone.now())
                self.confirmed_at = timezone.now()
        
        # Update guest stats after saving
        if self.guest:
            try:
                self.guest.update_stats()
            except Exception as e:
                print(f"⚠️ Warning: Could not update guest stats: {e}")
                # Continue anyway


class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('expired', 'Expired'),
    ]

    booking = models.ForeignKey('Booking', on_delete=models.CASCADE, related_name='payments')
    paymongo_session_id = models.CharField(max_length=100, blank=True)
    paymongo_payment_id = models.CharField(max_length=100, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    checkout_url = models.URLField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment #{self.id} — Booking #{self.booking_id} — {self.status}"


class BlockedDate(models.Model):
    """Dates that are blocked for maintenance, cleaning, or other reasons"""
    REASON_CHOICES = [
        ('maintenance', 'Maintenance'),
        ('cleaning', 'Deep Cleaning'),
        ('renovation', 'Renovation'),
        ('private_event', 'Private Event'),
        ('holiday', 'Holiday Closure'),
        ('other', 'Other'),
    ]
    
    room = models.ForeignKey(Room, on_delete=models.CASCADE, null=True, blank=True, 
                            help_text="Leave blank to block all facilities")
    date = models.DateField()
    reason = models.CharField(max_length=20, choices=REASON_CHOICES, default='maintenance')
    notes = models.TextField(blank=True, help_text="Additional details about the closure")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['room', 'date']
        ordering = ['date']
    
    def __str__(self):
        room_name = self.room.name if self.room else "All Facilities"
        return f"{room_name} - {self.date} ({self.get_reason_display()})"



class SiteSettings(models.Model):
    """Singleton model for site-wide settings"""
    # Map settings
    map_latitude = models.DecimalField(
        max_digits=10, 
        decimal_places=7, 
        default=6.3500,
        help_text="Latitude coordinate for map location"
    )
    map_longitude = models.DecimalField(
        max_digits=10, 
        decimal_places=7, 
        default=124.9500,
        help_text="Longitude coordinate for map location"
    )
    map_zoom = models.IntegerField(
        default=15,
        help_text="Default zoom level (1-18)"
    )
    map_marker_title = models.CharField(
        max_length=200,
        default="House of Marley Garden Resort & Leisure",
        help_text="Title shown on map marker"
    )
    map_marker_description = models.TextField(
        default="National Highway corner Salada St., Brgy. Poblacion, Tupi, South Cotabato",
        help_text="Description shown on map marker popup"
    )
    
    # Contact info
    contact_phone = models.CharField(max_length=50, default="09399021473")
    contact_email = models.EmailField(default="info@houseofmarley.com", blank=True)
    contact_address = models.TextField(
        default="National Highway corner Salada Street, Barangay Poblacion, Tupi, South Cotabato"
    )
    
    # Social media
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Site Settings"
        verbose_name_plural = "Site Settings"
    
    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        self.pk = 1
        super().save(*args, **kwargs)
        # Clear cache when settings are updated
        cache.delete('site_settings')
    
    def delete(self, *args, **kwargs):
        # Prevent deletion
        pass
    
    @classmethod
    def load(cls):
        """Load settings from cache or database"""
        settings = cache.get('site_settings')
        if settings is None:
            settings, created = cls.objects.get_or_create(pk=1)
            cache.set('site_settings', settings, 3600)  # Cache for 1 hour
        return settings
    
    def __str__(self):
        return "Site Settings"



class ChatConversation(models.Model):
    """Chat conversation between visitor and admin"""
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('closed', 'Closed'),
    ]
    
    visitor_name = models.CharField(max_length=100, blank=True, default="Guest")
    visitor_email = models.EmailField(blank=True)
    session_id = models.CharField(max_length=100, unique=True, help_text="Unique session identifier")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_message_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-last_message_at']
        verbose_name = "Chat Conversation"
        verbose_name_plural = "Chat Conversations"
    
    def __str__(self):
        return f"Chat with {self.visitor_name} - {self.created_at.strftime('%b %d, %Y %I:%M %p')}"
    
    def get_unread_count(self):
        """Get count of unread messages from visitor"""
        return self.messages.filter(is_from_admin=False, is_read=False).count()


class ChatMessage(models.Model):
    """Individual chat message"""
    conversation = models.ForeignKey(ChatConversation, on_delete=models.CASCADE, related_name='messages')
    message = models.TextField()
    is_from_admin = models.BooleanField(default=False)
    admin_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        sender = "Admin" if self.is_from_admin else "Visitor"
        return f"{sender}: {self.message[:50]}"
