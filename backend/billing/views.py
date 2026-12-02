import logging

from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from users.permissions import IsOrgAdmin
from . import paymob
from .limits import effective_plan, usage
from .models import Payment
from .plans import PAID_PLANS, PLANS
from .services import activate_payment, mark_failed

log = logging.getLogger(__name__)


def _plans_payload():
    return [{"key": k, "price_egp": v["price_egp"], "limits": v["limits"]} for k, v in PLANS.items()]


class PlansView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response(_plans_payload())


class SubscriptionView(APIView):
    def get(self, request):
        org = request.user.organization
        plan = effective_plan(org)
        sub = getattr(org, "subscription", None)
        return Response({
            "plan": plan,
            "purchased_plan": org.plan,
            "period_end": sub.current_period_end if sub else None,
            "limits": PLANS[plan]["limits"],
            "usage": usage(org),
            "plans": _plans_payload(),
            "mock": settings.BILLING_MOCK,
            "payments": [
                {"reference": p.reference, "plan": p.plan, "amount": p.amount_cents / 100,
                 "status": p.status, "created_at": p.created_at}
                for p in org.payments.all()[:10]
            ],
        })


class CheckoutView(APIView):
    permission_classes = [IsOrgAdmin]

    def post(self, request):
        plan = request.data.get("plan")
        phone = str(request.data.get("phone", "")).strip()
        if plan not in PAID_PLANS:
            return Response({"detail": "Invalid plan."}, status=400)
        if not settings.BILLING_MOCK and len(phone) < 8:
            return Response({"detail": "A valid phone number is required."}, status=400)

        payment = Payment.objects.create(
            organization=request.user.organization,
            plan=plan,
            amount_cents=PLANS[plan]["price_egp"] * 100,
            currency="EGP",
            provider="mock" if settings.BILLING_MOCK else "paymob",
            created_by=request.user,
        )
        if settings.BILLING_MOCK:
            return Response({"mock": True, "reference": payment.reference})
        try:
            url = paymob.create_checkout(payment, request.user, phone)
        except paymob.PaymobError as e:
            payment.status = "failed"
            payment.save(update_fields=["status"])
            log.error("Paymob checkout failed: %s", e)
            return Response({"detail": "Payment provider error, try again later."}, status=502)
        return Response({"checkout_url": url, "reference": payment.reference})


class MockConfirmView(APIView):
    """Dev-only: pretend the gateway confirmed the payment. Disabled unless BILLING_MOCK."""

    permission_classes = [IsOrgAdmin]

    def post(self, request):
        if not settings.BILLING_MOCK:
            return Response(status=404)
        try:
            p = Payment.objects.get(
                reference=request.data.get("reference"), organization=request.user.organization
            )
        except Payment.DoesNotExist:
            return Response({"detail": "Payment not found."}, status=404)
        activate_payment(p.pk)
        return Response({"status": "paid"})


class PaymobWebhookView(APIView):
    """Server-to-server 'Transaction processed' callback. Authenticated only by the HMAC."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        obj = request.data.get("obj")
        if not isinstance(obj, dict) or not paymob.verify_hmac(obj, request.query_params.get("hmac")):
            return Response(status=403)

        ref = (obj.get("order") or {}).get("merchant_order_id")
        payment = Payment.objects.filter(reference=ref).first() if ref else None
        if payment is None:
            return Response({"status": "ignored"})

        if obj.get("pending") or obj.get("is_refunded") or obj.get("is_voided"):
            return Response({"status": "ignored"})

        if obj.get("success") is True:
            if obj.get("amount_cents") != payment.amount_cents or obj.get("currency") != payment.currency:
                log.error("Paymob amount mismatch for payment %s", payment.pk)
                return Response({"status": "amount_mismatch"})
            activate_payment(payment.pk, provider_transaction_id=obj.get("id"))
            return Response({"status": "paid"})

        mark_failed(payment.pk)
        return Response({"status": "failed"})
