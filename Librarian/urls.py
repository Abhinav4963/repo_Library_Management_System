from django.urls import path

from . import views

urlpatterns = [
    path('books/', views.book_list, name='book_list'),
    path('books/add/', views.book_add, name='book_add'),
    path('books/<int:book_id>/edit/', views.book_edit, name='book_edit'),
    path('books/<int:book_id>/delete/', views.book_delete, name='book_delete'),
    path('borrow/<int:borrow_id>/accept/', views.accept_borrow_request, name='accept_borrow_request'),
    path('return/<int:borrow_id>/accept/', views.accept_return_request, name='accept_return_request'),
    path('fine/<int:borrow_id>/verify-cash/', views.verify_cash_fine_payment, name='verify_cash_fine_payment'),
]
