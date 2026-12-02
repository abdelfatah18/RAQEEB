from django.contrib import admin

from .models import Payment, Subscription


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("organization", "plan", "amount_cents", "status", "provider", "created_at")
    list_filter = ("status", "plan", "provider")
    search_fields = ("reference", "organization__name")


admin.site.register(Subscription)
