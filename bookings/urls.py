from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('rooms/', views.rooms_list, name='rooms'),
    path('rooms/<int:room_id>/', views.room_detail, name='room_detail'),
    path('rooms/<int:room_id>/booked-dates/', views.get_booked_dates, name='booked_dates'),
    path('api/bookings/', views.create_booking, name='create_booking'),
    path('api/check-availability/', views.check_availability, name='check_availability'),
    path('availability/', views.availability_calendar, name='availability_calendar'),

    # Auth
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Customer dashboard
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('booking/<int:booking_id>/', views.booking_detail_view, name='booking_detail'),
    path('booking/<int:booking_id>/pass/', views.booking_pass_view, name='booking_pass'),
    path('booking/<int:booking_id>/update-status/', views.update_booking_status, name='update_booking_status'),

    # Admin panel
    path('panel/', views.panel_dashboard, name='panel_dashboard'),
    path('panel/bookings/', views.panel_bookings, name='panel_bookings'),
    path('panel/bookings/calendar/', views.panel_booking_calendar, name='panel_booking_calendar'),
    path('panel/bookings/<int:booking_id>/', views.panel_booking_detail, name='panel_booking_detail'),
    path('panel/customers/', views.panel_customers, name='panel_customers'),
    path('panel/customers/<int:user_id>/', views.panel_customer_detail, name='panel_customer_detail'),
    path('panel/rooms/', views.panel_rooms, name='panel_rooms'),
    path('panel/rooms/add/', views.panel_room_add, name='panel_room_add'),
    path('panel/rooms/<int:room_id>/edit/', views.panel_room_edit, name='panel_room_edit'),
    path('panel/rooms/<int:room_id>/delete/', views.panel_room_delete, name='panel_room_delete'),
    path('panel/rooms/<int:room_id>/toggle/', views.panel_room_toggle, name='panel_room_toggle'),
    path('panel/chats/', views.panel_chats, name='panel_chats'),
    path('panel/chats/<int:chat_id>/', views.panel_chat_detail, name='panel_chat_detail'),
    path('panel/chats/<int:chat_id>/toggle-status/', views.panel_chat_toggle_status, name='panel_chat_toggle_status'),

    # Reservation wizard
    path('reserve/', views.reserve_wizard, name='reserve'),
    path('reserve/step2/', views.reserve_step2, name='reserve_step2'),
    path('reserve/step3/', views.reserve_step3, name='reserve_step3'),
    path('reserve/confirm/', views.reserve_confirm, name='reserve_confirm'),
    path('reserve/success/<int:booking_id>/', views.reserve_success, name='reserve_success'),
    
    # Blocked dates management
    path('panel/blocked-dates/', views.panel_blocked_dates, name='panel_blocked_dates'),
    path('panel/blocked-dates/<int:blocked_id>/delete/', views.panel_blocked_date_delete, name='panel_blocked_date_delete'),

    # Payment
    path('payment/checkout/<int:booking_id>/', views.payment_checkout, name='payment_checkout'),
    path('payment/success/<int:booking_id>/',  views.payment_success,  name='payment_success'),
    path('payment/cancel/<int:booking_id>/',   views.payment_cancel,   name='payment_cancel'),
    
    # Chat API
    path('api/chat/send/', views.chat_send_message, name='chat_send'),
    path('api/chat/messages/', views.chat_get_messages, name='chat_messages'),
    path('api/chat/poll/', views.chat_poll_messages, name='chat_poll'),
    path('api/chat/mark-read/', views.chat_mark_read, name='chat_mark_read'),
    path('api/chat/admin/send/', views.admin_chat_send, name='admin_chat_send'),
]
