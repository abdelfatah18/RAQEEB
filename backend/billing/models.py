import uuid

from django.conf import settings
from django.db import models


def new_reference():
    return uuid.uuid4().hex


class Subscription(models.Model):
    organization = models.OneToOneField(
        "users.Organization", on_delete=models.CASCADE, related_name="subscription"
    )
    plan = models.CharField(max_length=20, default="free")
    current_period_end = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.organization} - {self.plan}"


class Payment(models.Model):
    STATUS_CHOICES = [("pending", "Pending"), ("paid", "Paid"), ("failed", "Failed")]

    organization = models.ForeignKey(
        "users.Organization", on_delete=models.CASCADE, related_name="payments"
    )
    plan = models.CharField(max_length=20)
    amount_cents = models.PositiveIntegerField()
    currency = models.CharField(max_length=3, default="EGP")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    provider = models.CharField(max_length=20, default="paymob")
    # sent to the gateway as our own reference; comes back in the webhook
    reference = models.CharField(max_length=40, unique=True, default=new_reference)
    provider_transaction_id = models.BigIntegerField(null=True, blank=True, unique=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.organization} {self.plan} {self.status}"
