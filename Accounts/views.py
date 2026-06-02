from django.contrib import messages
from django.contrib.auth.hashers import check_password, make_password
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from .models import BookTable, BorrowTable, LibrarianTable, StudentTable, UserTable


def _password_matches(raw_password, stored_password):
    if not raw_password or not stored_password:
        return False

    return check_password(raw_password, stored_password) or raw_password == stored_password


def _upgrade_plain_password(record, raw_password):
    if record is not None and record.password == raw_password:
        record.password = make_password(raw_password)
        record.save(update_fields=['password'])


def _role(request):
    return request.session.get('role')


def _student(request):
    return StudentTable.objects.filter(username=request.session.get('username')).first()


def _reports_context():
    borrows = BorrowTable.objects.select_related('book').order_by('-borrowed_on')
    return {
        'user_count': UserTable.objects.count(),
        'student_count': StudentTable.objects.count(),
        'librarian_count': LibrarianTable.objects.count(),
        'book_count': BookTable.objects.count(),
        'students': StudentTable.objects.order_by('name'),
        'librarians': LibrarianTable.objects.order_by('name'),
        'books': BookTable.objects.order_by('title'),
        'borrowed_count': BorrowTable.objects.filter(status=BorrowTable.BORROWED).count(),
        'recent_borrows': borrows[:8],
        'latest_books': BookTable.objects.order_by('-id')[:8],
        'category_stock': BookTable.objects.values('category').annotate(total=Count('id')).order_by('category'),
        'total_fines': sum(borrow.fine_amount for borrow in borrows),
        'fine_rows': borrows.exclude(fine_payment_status=BorrowTable.UNPAID)[:8],
    }


def login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = UserTable.objects.filter(username=username).first()
        librarian = LibrarianTable.objects.filter(username=username).first()

        user_ok = user is not None and _password_matches(password, user.password)
        librarian_ok = librarian is not None and _password_matches(password, librarian.password)

        if not user_ok and not librarian_ok:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'Accounts/login.html')

        user_role = user.role.strip().lower() if user is not None else ''

        if librarian_ok or (user_ok and user_role == 'librarian'):
            role = 'librarian'
            if user is None:
                user = UserTable.objects.create(
                    username=username,
                    password=make_password(password),
                    role=role,
                )
            elif user_role != role:
                user.role = role
                user.save(update_fields=['role'])
        else:
            role = user_role

        if role not in ('admin', 'librarian', 'student'):
            messages.error(request, 'This account has an invalid role.')
            return render(request, 'Accounts/login.html')

        _upgrade_plain_password(user, password)
        _upgrade_plain_password(librarian, password)

        request.session['user_id'] = user.id
        request.session['username'] = user.username
        request.session['role'] = role

        messages.success(request, 'Login successful.')
        if role == 'admin':
            return redirect('admin_dashboard')
        if role == 'librarian':
            return redirect('librarian_dashboard')
        return redirect('student_dashboard')

    return render(request, 'Accounts/login.html')


def logout(request):
    request.session.flush()
    messages.success(request, 'Logged out successfully.')
    return redirect('login')


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if UserTable.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'Accounts/register.html')

        password_hash = make_password(password)
        UserTable.objects.create(username=username, password=password_hash, role='student')
        StudentTable.objects.create(
            name=request.POST.get('name', '').strip(),
            email=request.POST.get('email', '').strip(),
            course=request.POST.get('course', '').strip(),
            age=request.POST.get('age'),
            username=username,
            password=password_hash,
        )

        messages.success(request, 'Registration successful. Please login.')
        return redirect('login')

    return render(request, 'Accounts/register.html')


def admin_dashboard(request):
    if _role(request) != 'admin':
        messages.error(request, 'Please login as admin to access this page.')
        return redirect('login')

    context = {'username': request.session.get('username'), **_reports_context()}
    return render(request, 'Administrator/admin_dashboard.html', context)


def student_dashboard(request):
    if _role(request) != 'student':
        messages.error(request, 'Please login as student to access this page.')
        return redirect('login')

    student = _student(request)
    if student is None:
        messages.error(request, 'Student profile not found.')
        return redirect('login')

    borrows = BorrowTable.objects.filter(student_email=student.email).select_related('book').order_by('-borrowed_on')
    active_statuses = [BorrowTable.BORROW_REQUESTED, BorrowTable.BORROWED, BorrowTable.RETURN_REQUESTED]
    active_book_ids = set(borrows.filter(status__in=active_statuses).values_list('book_id', flat=True))

    return render(request, 'Student/student_dashboard.html', {
        'username': request.session.get('username'),
        'student': student,
        'section': request.GET.get('section', 'dashboard'),
        'books': BookTable.objects.order_by('title'),
        'borrow_rows': borrows,
        'active_book_ids': active_book_ids,
        'active_borrows': borrows.filter(status__in=active_statuses),
    })


def borrow_book(request, book_id):
    if _role(request) != 'student':
        messages.error(request, 'Please login as student to borrow books.')
        return redirect('login')

    student = _student(request)
    book = get_object_or_404(BookTable, id=book_id)
    active_statuses = [BorrowTable.BORROW_REQUESTED, BorrowTable.BORROWED, BorrowTable.RETURN_REQUESTED]

    if BorrowTable.objects.filter(student_email=student.email, book=book, status__in=active_statuses).exists():
        messages.error(request, 'You already have an active request for this book.')
    else:
        BorrowTable.objects.create(student_email=student.email, book=book)
        messages.success(request, 'Borrow request sent.')

    return redirect('/student/dashboard/?section=available-books')


def request_return(request, borrow_id):
    if _role(request) != 'student':
        messages.error(request, 'Please login as student to request returns.')
        return redirect('login')

    student = _student(request)
    borrow = get_object_or_404(BorrowTable, id=borrow_id, student_email=student.email)
    if borrow.status == BorrowTable.BORROWED:
        borrow.status = BorrowTable.RETURN_REQUESTED
        borrow.save(update_fields=['status'])
        messages.success(request, 'Return request sent.')

    return redirect('/student/dashboard/?section=my-books')


def pay_fine_online(request, borrow_id):
    if _role(request) != 'student':
        messages.error(request, 'Please login as student to pay fines.')
        return redirect('login')

    student = _student(request)
    borrow = get_object_or_404(BorrowTable, id=borrow_id, student_email=student.email)
    borrow.fine_payment_status = BorrowTable.ONLINE_PAID
    borrow.fine_paid_amount = borrow.fine_amount
    borrow.save(update_fields=['fine_payment_status', 'fine_paid_amount'])
    messages.success(request, 'Fine payment recorded.')
    return redirect('/student/dashboard/?section=my-books')


def report_cash_fine_payment(request, borrow_id):
    if _role(request) != 'student':
        messages.error(request, 'Please login as student to report cash payments.')
        return redirect('login')

    student = _student(request)
    borrow = get_object_or_404(BorrowTable, id=borrow_id, student_email=student.email)
    borrow.fine_payment_status = BorrowTable.CASH_PENDING
    borrow.fine_paid_amount = borrow.fine_amount
    borrow.save(update_fields=['fine_payment_status', 'fine_paid_amount'])
    messages.success(request, 'Cash payment submitted.')
    return redirect('/student/dashboard/?section=my-books')


def librarian_dashboard(request):
    if _role(request) != 'librarian':
        messages.error(request, 'Please login as librarian to access this page.')
        return redirect('login')

    books = BookTable.objects.order_by('-id')
    borrows = BorrowTable.objects.select_related('book').order_by('-borrowed_on')
    context = {
        'username': request.session.get('username'),
        'librarian': LibrarianTable.objects.filter(username=request.session.get('username')).first(),
        'total_books': books.count(),
        'category_count': books.values('category').distinct().count(),
        'author_count': books.values('author').distinct().count(),
        'pending_requests': borrows.filter(status__in=[BorrowTable.BORROW_REQUESTED, BorrowTable.RETURN_REQUESTED]).count(),
        'borrowed_books': borrows.filter(status=BorrowTable.BORROWED).count(),
        'borrow_requests': borrows.filter(status=BorrowTable.BORROW_REQUESTED),
        'return_requests': borrows.filter(status=BorrowTable.RETURN_REQUESTED),
        'cash_requests': borrows.filter(fine_payment_status=BorrowTable.CASH_PENDING),
        'active_borrows': borrows.filter(status=BorrowTable.BORROWED),
        'recent_books': books[:8],
        'category_stock': books.values('category').annotate(total=Count('id')).order_by('category'),
    }
    return render(request, 'Librarian/librarian_dashboard.html', context)
