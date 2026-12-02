from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Payment, Subscription
from .plans import PERIOD_DAYS


def _activate(payment_id, provider_transaction_id=None):
    with transaction.atomic():
        p = Payment.objects.select_for_update().select_related("organization").get(pk=payment_id)
        if p.status == "paid":
            return p, False
        now = timezone.now()
        p.status = "paid"
        p.paid_at = now
        p.provider_transaction_id = provider_transaction_id
        p.save(update_fields=["status", "paid_at", "provider_transaction_id"])

        org = p.organization
        sub, _ = Subscription.objects.select_for_update().get_or_create(
            organization=org, defaults={"plan": p.plan}
        )
        start = now
        if sub.plan == p.plan and sub.current_period_end and sub.current_period_end > now:
            start = sub.current_period_end  # renewing the same plan extends it
        sub.plan = p.plan
        sub.current_period_end = start + timedelta(days=PERIOD_DAYS)
        sub.save()
        org.plan = p.plan
        org.save(update_fields=["plan"])
        return p, True


def activate_payment(payment_id, provider_transaction_id=None):
    """Mark a payment paid and (re)activate the plan. Safe to call twice (webhooks retry)."""
    payment, changed = _activate(payment_id, provider_transaction_id)
    if changed:
        from notify import events

        events.payment_success(payment)
    return payment, changed


def mark_failed(payment_id):
    if Payment.objects.filter(pk=payment_id, status="pending").update(status="failed"):
        from notify import events

        events.payment_failed(Payment.objects.select_related("organization").get(pk=payment_id))
