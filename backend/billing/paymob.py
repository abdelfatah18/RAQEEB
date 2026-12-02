"""Thin Paymob (Egypt) client: create a payment intention + verify callback signatures.

Docs: https://developers.paymob.com/egypt  - verify the field list/auth header against
the docs and test in Paymob TEST mode before going live.
"""
import hashlib
import hmac as hmac_lib

from django.conf import settings


class PaymobError(Exception):
    pass


def _s(v):
    if v is True:
        return "true"
    if v is False:
        return "false"
    return "" if v is None else str(v)


def hmac_string(obj):
    """The 20 transaction fields, in Paymob's documented order, concatenated without separators."""
    src = obj.get("source_data") or {}
    order = obj.get("order") or {}
    values = [
        obj.get("amount_cents"), obj.get("created_at"), obj.get("currency"),
        obj.get("error_occured"), obj.get("has_parent_transaction"), obj.get("id"),
        obj.get("integration_id"), obj.get("is_3d_secure"), obj.get("is_auth"),
        obj.get("is_capture"), obj.get("is_refunded"), obj.get("is_standalone_payment"),
        obj.get("is_voided"), order.get("id"), obj.get("owner"), obj.get("pending"),
        src.get("pan"), src.get("sub_type"), src.get("type"), obj.get("success"),
    ]
    return "".join(_s(v) for v in values)


def verify_hmac(obj, received):
    secret = settings.PAYMOB_HMAC_SECRET
    if not secret or not received:
        return False
    digest = hmac_lib.new(secret.encode(), hmac_string(obj).encode(), hashlib.sha512).hexdigest()
    return hmac_lib.compare_digest(digest, str(received).lower())


def create_checkout(payment, user, phone):
    """Create a Paymob intention and return the hosted-checkout URL."""
    import requests

    name = (user.first_name or user.username).strip() or "Customer"
    body = {
        "amount": payment.amount_cents,
        "currency": payment.currency,
        "payment_methods": [int(settings.PAYMOB_INTEGRATION_ID)],
        "items": [{
            "name": f"{payment.plan} plan (30 days)",
            "amount": payment.amount_cents,
            "description": f"AI CRM {payment.plan} subscription",
            "quantity": 1,
        }],
        "billing_data": {
            "first_name": name,
            "last_name": user.last_name or "-",
            "email": user.email,
            "phone_number": phone,
        },
        "special_reference": payment.reference,
        "notification_url": f"{settings.PUBLIC_API_URL}/api/billing/paymob/webhook/",
        "redirection_url": f"{settings.FRONTEND_URL}/billing?ref={payment.reference}",
    }
    try:
        r = requests.post(
            f"{settings.PAYMOB_BASE_URL}/v1/intention/",
            json=body,
            headers={"Authorization": f"Token {settings.PAYMOB_SECRET_KEY}"},
            timeout=20,
        )
    except requests.RequestException as e:
        raise PaymobError(f"Could not reach Paymob: {e}") from e
    if r.status_code >= 400:
        raise PaymobError(f"Paymob rejected the request ({r.status_code}): {r.text[:300]}")
    secret = r.json().get("client_secret")
    if not secret:
        raise PaymobError("Paymob did not return a client_secret")
    return (
        f"{settings.PAYMOB_BASE_URL}/unifiedcheckout/"
        f"?publicKey={settings.PAYMOB_PUBLIC_KEY}&clientSecret={secret}"
    )
