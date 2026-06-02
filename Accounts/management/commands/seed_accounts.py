from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password

from Accounts.models import UserTable, StudentTable, LibrarianTable


class Command(BaseCommand):
    help = "Seed default accounts (admin/librarian/student) for login." 

    def handle(self, *args, **options):
        # Sensible defaults (you can change here)
        admin_username = "admin"
        admin_password = "admin123"

        librarian_username = "librarian"
        librarian_password = "librarian123"

        student_username = "student"
        student_password = "student123"

        # ADMIN: only in UserTable
        if not UserTable.objects.filter(username=admin_username, role="admin").exists():
            UserTable.objects.create(
                username=admin_username,
                password=make_password(admin_password),
                role="admin",
            )
            self.stdout.write(self.style.SUCCESS(f"Created admin: {admin_username}/{admin_password}"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Admin already exists: {admin_username}"))

        # LIBRARIAN: only in LibrarianTable
        if not LibrarianTable.objects.filter(username=librarian_username).exists():
            LibrarianTable.objects.create(
                name="Default Librarian",
                qualification="N/A",
                phone="0000000000",
                username=librarian_username,
                password=make_password(librarian_password),
            )
            self.stdout.write(self.style.SUCCESS(f"Created librarian: {librarian_username}/{librarian_password}"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Librarian already exists: {librarian_username}"))

        # STUDENT: in UserTable + StudentTable
        if not UserTable.objects.filter(username=student_username, role="student").exists():
            UserTable.objects.create(
                username=student_username,
                password=make_password(student_password),
                role="student",
            )
        if not StudentTable.objects.filter(username=student_username).exists():
            StudentTable.objects.create(
                name="Default Student",
                email="student@example.com",
                course="N/A",
                age=18,
                username=student_username,
                password=make_password(student_password),
            )
            self.stdout.write(self.style.SUCCESS(f"Created student: {student_username}/{student_password}"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Student already exists: {student_username}"))

        self.stdout.write(self.style.SUCCESS("Done seeding accounts."))

