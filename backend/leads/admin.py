from django.contrib import admin

from .models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "status", "source", "owner", "created_at")
    list_filter = ("status", "source", "organization")
    search_fields = ("name", "email", "company_name")
