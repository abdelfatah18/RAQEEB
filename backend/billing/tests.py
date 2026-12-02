import hashlib
import hmac as hmac_lib
from datetime import timedelta
from unittest import mock

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from billing import paymob
from billing.limits import effective_plan
from billing.models import Payment, Subscription
from billing.plans import PLANS
from users.models import Organization, User

SECRET = "test-hmac-secret"


def make_user(name, org, role="admin"):
    return User.objects.create_user(
        username=name, email=f"{name}@x.com", password="Str0ng!pass99", organization=org, role=role
    )


def signed_callback(payment, **overrides):
    obj = {
        "amount_cents": payment.amount_cents, "created_at": "2026-11-08T10:00:00.000000",
        "currency": payment.currency, "error_occured": False, "has_parent_transaction": False,
        "id": 777001, "integration_id": 123, "is_3d_secure": True, "is_auth": False,
        "is_capture": False, "is_refunded": False, "is_standalone_payment": True,
        "is_voided": False, "order": {"id": 99, "merchant_order_id": payment.reference},
        "owner": 5, "pending": False, "success": True,
        "source_data": {"pan": "2346", "sub_type": "MasterCard", "type": "card"},
    }
    obj.update(overrides)
    digest = hmac_lib.new(SECRET.encode(), paymob.hmac_string(obj).encode(), hashlib.sha512).hexdigest()
    return {"type": "TRANSACTION", "obj": obj}, digest


class HmacStringTests(APITestCase):
    def test_matches_paymob_documented_sample(self):
        # sample transaction from Paymob's HMAC documentation
        obj = {
            "amount_cents": 100, "created_at": "2020-03-25T18:39:44.719228", "currency": "OMR",
            "error_occured": False, "has_parent_transaction": False, "id": 2556706,
            "integration_id": 6741, "is_3d_secure": True, "is_auth": False, "is_capture": False,
            "is_refunded": False, "is_standalone_payment": True, "is_voided": False,
            "order": {"id": 4778239}, "owner": 4705, "pending": False, "success": True,
            "source_data": {"pan": "2346", "sub_type": "MasterCard", "type": "card"},
        }
        self.assertEqual(
            paymob.hmac_string(obj),
            "1002020-03-25T18:39:44.719228OMRfalsefalse25567066741truefalsefalsefalsetruefalse"
            "47782394705false2346MasterCardcardtrue",
        )


class BillingTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="A")
        self.admin = make_user("admin_a", self.org)
        self.agent = make_user("agent_a", self.org, role="agent")

    def test_free_plan_limit_blocks_creation(self):
        self.client.force_authenticate(self.admin)
        with mock.patch.dict(PLANS["free"]["limits"], {"leads": 2}):
            self.assertEqual(self.client.post("/api/leads/", {"name": "1"}).status_code, 201)
            self.assertEqual(self.client.post("/api/leads/", {"name": "2"}).status_code, 201)
            r = self.client.post("/api/leads/", {"name": "3"})
        self.assertEqual(r.status_code, 402)
        self.assertEqual(r.data["code"], "plan_limit")

    def test_team_limit(self):
        self.client.force_authenticate(self.admin)  # org already has 2 users = free limit
        r = self.client.post("/api/auth/team/", {
            "username": "third", "email": "t@x.com", "password": "Str0ng!pass99", "role": "agent",
        })
        self.assertEqual(r.status_code, 402)

    @override_settings(BILLING_MOCK=True)
    def test_mock_checkout_upgrades_plan(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/billing/checkout/", {"plan": "pro"}, format="json")
        self.assertTrue(r.data["mock"])
        self.client.post("/api/billing/mock-confirm/", {"reference": r.data["reference"]}, format="json")
        self.org.refresh_from_db()
        self.assertEqual(self.org.plan, "pro")
        self.assertEqual(effective_plan(self.org), "pro")
        self.assertEqual(self.client.get("/api/billing/subscription/").data["plan"], "pro")

    def test_agent_cannot_checkout(self):
        self.client.force_authenticate(self.agent)
        self.assertEqual(self.client.post("/api/billing/checkout/", {"plan": "pro"}, format="json").status_code, 403)

    @override_settings(BILLING_MOCK=False)
    def test_mock_confirm_disabled_when_not_mock(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post("/api/billing/mock-confirm/", {"reference": "x"}, format="json").status_code, 404)

    def test_expired_subscription_falls_back_to_free(self):
        self.org.plan = "pro"
        self.org.save()
        Subscription.objects.create(
            organization=self.org, plan="pro", current_period_end=timezone.now() - timedelta(days=1)
        )
        self.assertEqual(effective_plan(Organization.objects.get(pk=self.org.pk)), "free")


@override_settings(PAYMOB_HMAC_SECRET=SECRET)
class WebhookTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="B")
        self.admin = make_user("admin_b", self.org)
        self.payment = Payment.objects.create(
            organization=self.org, plan="pro", amount_cents=49900, currency="EGP"
        )

    def post(self, body, digest):
        return self.client.post(f"/api/billing/paymob/webhook/?hmac={digest}", body, format="json")

    def test_valid_callback_activates_plan_and_is_idempotent(self):
        body, digest = signed_callback(self.payment)
        self.assertEqual(self.post(body, digest).data["status"], "paid")
        self.org.refresh_from_db()
        self.assertEqual(self.org.plan, "pro")
        end1 = Subscription.objects.get(organization=self.org).current_period_end
        self.post(body, digest)  # Paymob retries
        self.assertEqual(Subscription.objects.get(organization=self.org).current_period_end, end1)

    def test_bad_signature_rejected(self):
        body, _ = signed_callback(self.payment)
        self.assertEqual(self.post(body, "deadbeef").status_code, 403)
        self.org.refresh_from_db()
        self.assertEqual(self.org.plan, "free")

    def test_tampered_amount_rejected(self):
        body, digest = signed_callback(self.payment, amount_cents=100)
        self.assertEqual(self.post(body, digest).data["status"], "amount_mismatch")
        self.org.refresh_from_db()
        self.assertEqual(self.org.plan, "free")

    def test_failed_payment_marked_failed(self):
        body, digest = signed_callback(self.payment, success=False)
        self.post(body, digest)
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, "failed")
