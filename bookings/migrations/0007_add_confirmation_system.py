# Generated migration for confirmation and pass system

from django.db import migrations, models
import hashlib


def generate_confirmation_codes(apps, schema_editor):
    """Generate confirmation codes for existing confirmed bookings"""
    Booking = apps.get_model('bookings', 'Booking')
    for booking in Booking.objects.filter(status='confirmed'):
        if not booking.confirmation_code:
            unique_string = f"{booking.id}-{booking.guest_email}-{booking.created_at}"
            hash_object = hashlib.md5(unique_string.encode())
            booking.confirmation_code = f"HOM-{hash_object.hexdigest()[:8].upper()}"
            booking.save(update_fields=['confirmation_code'])


class Migration(migrations.Migration):

    dependencies = [
        ('bookings', '0006_add_tagging_and_guest_system'),
    ]

    operations = [
        migrations.AddField(
            model_name='booking',
            name='confirmation_code',
            field=models.CharField(
                blank=True, null=True, unique=True,
                help_text='Unique confirmation code for entry',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='booking',
            name='qr_code_data',
            field=models.CharField(blank=True, help_text='Data for QR code generation', max_length=500, default=''),
        ),
        migrations.AddField(
            model_name='booking',
            name='confirmed_at',
            field=models.DateTimeField(blank=True, help_text='When the booking was confirmed', null=True),
        ),
        migrations.AddField(
            model_name='booking',
            name='checked_in_at',
            field=models.DateTimeField(blank=True, help_text='When guest checked in', null=True),
        ),
        migrations.RunPython(generate_confirmation_codes, migrations.RunPython.noop),
    ]
