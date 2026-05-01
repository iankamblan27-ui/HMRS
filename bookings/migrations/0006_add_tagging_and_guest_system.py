# Generated migration for tagging and guest system

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('bookings', '0005_blockeddate'),
    ]

    operations = [
        # Create Guest model
        migrations.CreateModel(
            name='Guest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('first_name', models.CharField(max_length=100)),
                ('last_name', models.CharField(max_length=100)),
                ('email', models.EmailField(max_length=254, unique=True)),
                ('phone', models.CharField(max_length=20)),
                ('address', models.TextField(blank=True)),
                ('notes', models.TextField(blank=True, help_text='Internal notes about the guest')),
                ('is_vip', models.BooleanField(default=False, help_text='Mark as VIP guest')),
                ('total_bookings', models.IntegerField(default=0)),
                ('total_spent', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('last_visit', models.DateField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
        
        # Add tags field to Booking
        migrations.AddField(
            model_name='booking',
            name='tags',
            field=models.CharField(
                blank=True,
                choices=[
                    ('walk-in', 'Walk-in'),
                    ('online', 'Online Booking'),
                    ('phone', 'Phone Reservation'),
                    ('repeat', 'Repeat Guest'),
                    ('vip', 'VIP'),
                    ('group', 'Group Booking'),
                    ('corporate', 'Corporate'),
                    ('special', 'Special Request'),
                ],
                help_text='Comma-separated tags',
                max_length=200
            ),
        ),
        
        # Add booking source field
        migrations.AddField(
            model_name='booking',
            name='booking_source',
            field=models.CharField(
                choices=[
                    ('website', 'Website'),
                    ('walk-in', 'Walk-in'),
                    ('phone', 'Phone'),
                    ('email', 'Email'),
                    ('social', 'Social Media'),
                    ('referral', 'Referral'),
                ],
                default='website',
                max_length=20
            ),
        ),
        
        # Add guest reference to Booking
        migrations.AddField(
            model_name='booking',
            name='guest',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='bookings',
                to='bookings.guest'
            ),
        ),
        
        # Add payment status
        migrations.AddField(
            model_name='booking',
            name='payment_status',
            field=models.CharField(
                choices=[
                    ('unpaid', 'Unpaid'),
                    ('partial', 'Partially Paid'),
                    ('paid', 'Fully Paid'),
                    ('refunded', 'Refunded'),
                ],
                default='unpaid',
                max_length=20
            ),
        ),
        
        # Add deposit amount
        migrations.AddField(
            model_name='booking',
            name='deposit_amount',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10),
        ),
    ]
