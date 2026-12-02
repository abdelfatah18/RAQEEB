from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Organization, User

admin.site.register(Organization)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("CRM", {"fields": ("role", "organization")}),)
    list_display = ("username", "email", "role", "organization", "is_active")
