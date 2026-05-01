from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Create admin and customer test accounts'

    def handle(self, *args, **options):
        # Create admin user
        admin_exists = User.objects.filter(email='admin@houseofmarley.com').exists()
        if not admin_exists:
            User.objects.create_user(
                username='admin',
                email='admin@houseofmarley.com',
                password='admin123',
                first_name='Admin',
                last_name='User',
                is_staff=True,
                is_superuser=True
            )
            self.stdout.write(self.style.SUCCESS('✅ Admin account created!'))
            self.stdout.write('   Email: admin@houseofmarley.com')
            self.stdout.write('   Password: admin123')
        else:
            self.stdout.write('ℹ️  Admin account already exists')

        # Create customer user
        customer_exists = User.objects.filter(email='customer@example.com').exists()
        if not customer_exists:
            User.objects.create_user(
                username='customer',
                email='customer@example.com',
                password='customer123',
                first_name='John',
                last_name='Doe',
                is_staff=False,
                is_superuser=False
            )
            self.stdout.write(self.style.SUCCESS('✅ Customer account created!'))
            self.stdout.write('   Email: customer@example.com')
            self.stdout.write('   Password: customer123')
        else:
            self.stdout.write('ℹ️  Customer account already exists')

        self.stdout.write(self.style.SUCCESS('\n✨ Accounts setup complete!'))
