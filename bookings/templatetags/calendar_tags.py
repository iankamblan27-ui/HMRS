from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get item from dictionary"""
    if dictionary is None:
        return None
    return dictionary.get(key)

@register.filter
def filter_room_bookings(bookings, room):
    """Filter bookings by room"""
    if not bookings:
        return []
    return [b for b in bookings if b.room.id == room.id]

@register.filter
def get_room_occupancy(occupancy_dict, room_id):
    """Get occupancy count for a specific room"""
    if not occupancy_dict:
        return 0
    return occupancy_dict.get(room_id, 0)

@register.filter
def count_checkins(bookings):
    """Count check-ins in a list of bookings"""
    return len(bookings) if bookings else 0

@register.filter
def count_checkouts(bookings):
    """Count check-outs in a list of bookings"""
    return len(bookings) if bookings else 0
