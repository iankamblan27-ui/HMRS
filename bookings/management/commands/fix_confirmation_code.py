from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Fix confirmation_code column to allow NULL values'

    def handle(self, *args, **options):
        self.stdout.write("=" * 60)
        self.stdout.write("FIXING CONFIRMATION_CODE COLUMN")
        self.stdout.write("=" * 60)

        try:
            with connection.cursor() as cursor:
                # Check current column
                self.stdout.write("\n[1] Checking current column...")
                cursor.execute("DESCRIBE bookings_booking")
                columns = cursor.fetchall()
                
                for col in columns:
                    if col[0] == 'confirmation_code':
                        self.stdout.write(f"Current: Null={col[2]}")
                
                # Fix the column
                self.stdout.write("\n[2] Fixing column...")
                cursor.execute("""
                    ALTER TABLE bookings_booking 
                    MODIFY COLUMN confirmation_code VARCHAR(20) NULL
                """)
                
                self.stdout.write(self.style.SUCCESS("✅ Column modified!"))
                
                # Verify
                self.stdout.write("\n[3] Verifying...")
                cursor.execute("DESCRIBE bookings_booking")
                columns = cursor.fetchall()
                
                for col in columns:
                    if col[0] == 'confirmation_code':
                        if col[2] == 'YES':
                            self.stdout.write(self.style.SUCCESS("✅ SUCCESS! Column now allows NULL"))
                        else:
                            self.stdout.write(self.style.ERROR("❌ FAILED! Column still NOT NULL"))
                
                self.stdout.write("\n" + "=" * 60)
                self.stdout.write("DONE! Try creating a booking now.")
                self.stdout.write("=" * 60)
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\n❌ Error: {e}"))
            import traceback
            traceback.print_exc()
