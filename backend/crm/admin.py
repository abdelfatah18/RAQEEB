from django.contrib import admin

from .models import Company, Contact, Deal, Note, Task

for m in (Company, Contact, Deal, Task, Note):
    admin.site.register(m)
