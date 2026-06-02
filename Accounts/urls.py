from django.urls import path

from Accounts.views import *

urlpatterns = [
    path('', login, name='home'),
    path('login/', login, name='login'),
    path('logout/', logout, name='logout'),
    path('register/', register, name='register'),
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),
    path('student-dashboard/', student_dashboard, name='student_dashboard'),
    path('student/dashboard/', student_dashboard, name='student_dashboard_alt'),
    path('student/borrow/<int:book_id>/', borrow_book, name='borrow_book'),
    path('student/return/<int:borrow_id>/', request_return, name='request_return'),
    path('student/fine/<int:borrow_id>/pay-online/', pay_fine_online, name='pay_fine_online'),
    path('student/fine/<int:borrow_id>/cash-paid/', report_cash_fine_payment, name='report_cash_fine_payment'),
    path('librarian-dashboard/', librarian_dashboard, name='librarian_dashboard'),
]
