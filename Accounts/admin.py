from django.contrib import admin

from .models import BookTable, BorrowTable, LibrarianTable, StudentTable, UserTable

# Register your models here.
admin.site.register(UserTable)
admin.site.register(StudentTable)
admin.site.register(LibrarianTable)
admin.site.register(BookTable)
admin.site.register(BorrowTable)
