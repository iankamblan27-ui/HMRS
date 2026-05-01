from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('bookings', '0002_add_pricing_and_admin_features'),
    ]

    operations = [
        migrations.AddField(
            model_name='room',
            name='total_units',
            field=models.PositiveIntegerField(default=1, help_text='Total number of this facility (e.g. 10 cottages)'),
        ),
    ]
