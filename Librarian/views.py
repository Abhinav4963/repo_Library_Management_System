from datetime import timedelta

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from Accounts.models import BookTable, BorrowTable


def _require_librarian(request):
    return request.session.get('role') == 'librarian'


def _require_book_viewer(request):
    return request.session.get('role') in ['admin', 'librarian']


def book_list(request):
    if not _require_book_viewer(request):
        messages.error(request, 'Please login to view books.')
        return redirect('login')

    return render(request, 'Librarian/view_books.html', {
        'books': BookTable.objects.order_by('title'),
        'can_manage': _require_librarian(request),
    })


def book_add(request):
    if not _require_librarian(request):
        messages.error(request, 'Only librarians can add books.')
        return redirect('login')

    if request.method == 'POST':
        BookTable.objects.create(
            title=request.POST.get('title', '').strip(),
            author=request.POST.get('author', '').strip(),
            category=request.POST.get('category', '').strip(),
            publication_date=request.POST.get('publication_date'),
        )
        messages.success(request, 'Book added successfully.')
        return redirect('book_list')

    return render(request, 'Librarian/book_form.html', {'form_title': 'Add Book'})


def book_edit(request, book_id):
    if not _require_librarian(request):
        messages.error(request, 'Only librarians can edit books.')
        return redirect('login')

    book = get_object_or_404(BookTable, id=book_id)

    if request.method == 'POST':
        book.title = request.POST.get('title', '').strip()
        book.author = request.POST.get('author', '').strip()
        book.category = request.POST.get('category', '').strip()
        book.publication_date = request.POST.get('publication_date')
        book.save()
        messages.success(request, 'Book updated successfully.')
        return redirect('book_list')

    return render(request, 'Librarian/book_form.html', {
        'book': book,
        'form_title': 'Edit Book',
    })


def book_delete(request, book_id):
    if not _require_librarian(request):
        messages.error(request, 'Only librarians can delete books.')
        return redirect('login')

    book = get_object_or_404(BookTable, id=book_id)

    if request.method == 'POST':
        book.delete()
        messages.success(request, 'Book deleted successfully.')
        return redirect('book_list')

    return render(request, 'Librarian/delete_book.html', {'book': book})


def accept_borrow_request(request, borrow_id):
    if not _require_librarian(request):
        messages.error(request, 'Please login as librarian to accept borrow requests.')
        return redirect('login')

    borrow = get_object_or_404(BorrowTable, id=borrow_id, status=BorrowTable.BORROW_REQUESTED)
    due_at = timezone.now() + timedelta(minutes=1)
    borrow.status = BorrowTable.BORROWED
    borrow.borrowed_on = timezone.now()
    borrow.due_at = due_at
    borrow.due_date = due_at.date()
    borrow.save(update_fields=['status', 'borrowed_on', 'due_at', 'due_date'])
    messages.success(request, 'Borrow accepted.')
    return redirect('librarian_dashboard')


def accept_return_request(request, borrow_id):
    if not _require_librarian(request):
        messages.error(request, 'Please login as librarian to accept return requests.')
        return redirect('login')

    borrow = get_object_or_404(BorrowTable, id=borrow_id, status=BorrowTable.RETURN_REQUESTED)
    if borrow.fine_amount > 0 and not borrow.fine_is_paid:
        messages.error(request, 'Return blocked until the fine is paid or verified.')
        return redirect('librarian_dashboard')

    borrow.status = BorrowTable.RETURNED
    borrow.save(update_fields=['status'])
    messages.success(request, 'Return accepted.')
    return redirect('librarian_dashboard')


def verify_cash_fine_payment(request, borrow_id):
    if not _require_librarian(request):
        messages.error(request, 'Please login as librarian to verify cash payments.')
        return redirect('login')

    borrow = get_object_or_404(BorrowTable, id=borrow_id, fine_payment_status=BorrowTable.CASH_PENDING)
    borrow.fine_payment_status = BorrowTable.CASH_VERIFIED
    borrow.save(update_fields=['fine_payment_status'])
    messages.success(request, 'Cash payment verified.')
    return redirect('librarian_dashboard')
