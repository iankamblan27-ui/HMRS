"""
Management command to set total_units for existing facilities
Usage: python manage.py set_facility_units
"""
from django.core.management.base import BaseCommand
from bookings.models import Room


class Command(BaseCommand):
    help = 'Set total_units for existing facilities'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('\nSetting facility unit counts...'))
        
        # Example: Set cottages to 10 units
        cottages = Room.objects.filter(room_type='cottage')
        if cottages.exists():
            cottages.update(total_units=10)
            self.stdout.write(self.style.SUCCESS(f'✓ Set {cottages.count()} cottage(s) to 10 units'))
        
        # Example: Set big kubos to 5 units
        big_kubos = Room.objects.filter(room_type='big_kubo')
        if big_kubos.exists():
            big_kubos.update(total_units=5)
            self.stdout.write(self.style.SUCCESS(f'✓ Set {big_kubos.count()} big kubo(s) to 5 units'))
        
        # Example: Set gazebos to 8 units
        gazebos = Room.objects.filter(room_type='gazebo')
        if gazebos.exists():
            gazebos.update(total_units=8)
            self.stdout.write(self.style.SUCCESS(f'✓ Set {gazebos.count()} gazebo(s) to 8 units'))
        
        # Example: Set karaoke rooms to 2 units
        karaoke = Room.objects.filter(room_type='karaoke')
        if karaoke.exists():
            karaoke.update(total_units=2)
            self.stdout.write(self.style.SUCCESS(f'✓ Set {karaoke.count()} karaoke room(s) to 2 units'))
        
        # Set other room types to 1 unit (single rooms, twin beds, family rooms)
        other_types = ['single_room', 'twin_bed', 'family_room']
        for room_type in other_types:
            rooms = Room.objects.filter(room_type=room_type)
            if rooms.exists():
                rooms.update(total_units=1)
                self.stdout.write(self.style.SUCCESS(f'✓ Set {rooms.count()} {room_type.replace("_", " ")}(s) to 1 unit'))
        
        self.stdout.write(self.style.SUCCESS('\n✓ All facility units have been set!'))
        self.stdout.write(self.style.WARNING('\nNote: You can adjust these values in the admin panel under Rooms → Edit'))
