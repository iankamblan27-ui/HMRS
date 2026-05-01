# Generated manually to fix confirmation_code nullable issue

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('bookings', '0009_add_payment_model'),
    ]

    operations = [
        migrations.AlterField(
            model_name='booking',
            name='confirmation_code',
            field=models.CharField(blank=True, help_text='Unique confirmation code for entry', max_length=20, null=True, unique=True),
        ),
    ]
