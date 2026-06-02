from django.db import models
from django.utils import timezone


# Create your models here.
class UserTable(models.Model):
    username = models.CharField(max_length=100)
    password = models.CharField(max_length=100)
    role = models.CharField(max_length=100)


class StudentTable(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    course = models.CharField(max_length=100)
    age = models.IntegerField()
    password = models.CharField(max_length=100, default='')
    username = models.CharField(max_length=100, default='')


class LibrarianTable(models.Model):
    name = models.CharField(max_length=100)
    qualification = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    username = models.CharField(max_length=100, default='')
    password = models.CharField(max_length=100, default='')


class BookTable(models.Model):
    title = models.CharField(max_length=100)
    author = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    publication_date = models.DateField()

    def __str__(self):
        return self.title


class BorrowTable(models.Model):
    BORROW_REQUESTED = 'borrow_requested'
    BORROWED = 'borrowed'
    RETURN_REQUESTED = 'return_requested'
    RETURNED = 'returned'

    STATUS_CHOICES = [
        (BORROW_REQUESTED, 'Borrow Requested'),
        (BORROWED, 'Borrowed'),
        (RETURN_REQUESTED, 'Return Requested'),
        (RETURNED, 'Returned'),
    ]

    UNPAID = 'unpaid'
    ONLINE_PAID = 'online_paid'
    CASH_PENDING = 'cash_pending'
    CASH_VERIFIED = 'cash_verified'

    FINE_PAYMENT_CHOICES = [
        (UNPAID, 'Unpaid'),
        (ONLINE_PAID, 'Online Paid'),
        (CASH_PENDING, 'Cash Pending'),
        (CASH_VERIFIED, 'Cash Verified'),
    ]

    student_email = models.EmailField()
    book = models.ForeignKey(BookTable, on_delete=models.CASCADE)
    borrowed_on = models.DateTimeField(default=timezone.now)
    due_date = models.DateField(null=True, blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=BORROW_REQUESTED,
    )
    fine_payment_status = models.CharField(
        max_length=20,
        choices=FINE_PAYMENT_CHOICES,
        default=UNPAID,
    )
    fine_paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    @property
    def overdue_minutes(self):
        if self.status not in [self.BORROWED, self.RETURN_REQUESTED] or not self.due_at:
            return 0

        seconds = (timezone.now() - self.due_at).total_seconds()
        if seconds <= 0:
            return 0

        return int(seconds // 60)

    @property
    def overdue_days(self):
        return self.overdue_minutes // (24 * 60)

    @property
    def fine_amount(self):
        return self.overdue_minutes * 10

    @property
    def fine_is_paid(self):
        return self.fine_payment_status in [self.ONLINE_PAID, self.CASH_VERIFIED]

    def __str__(self):
        return f'{self.student_email} - {self.book.title}'
