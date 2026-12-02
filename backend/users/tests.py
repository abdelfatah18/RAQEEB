import re
from unittest import mock

from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from users.models import Organization, User

PW = "Str0ng!pass99"


def make_user(name, org, role="admin", verified=True):
    return User.objects.create_user(
        username=name, email=f"{name}@x.com", password=PW, organization=org, role=role, email_verified=verified
    )


def link_params(message):
    m = re.search(r"uid=([^&\s]+)&token=([^\s]+)", message.body)
    return {"uid": m.group(1), "token": m.group(2)}


class EmailVerificationTests(APITestCase):
    def setUp(self):
        cache.clear()

    def register(self, **extra):
        data = {"username": "new", "email": "new@x.com", "password": PW, "organization_name": "Acme", **extra}
        return self.client.post("/api/auth/register/", data)

    def login(self, username="new", password=PW):
        return self.client.post("/api/token/", {"username": username, "password": password}, format="json")

    def test_register_sends_link_and_blocks_login_until_confirmed(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["new@x.com"])
        r = self.login()
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.data["code"], "email_not_verified")

        r = self.client.post("/api/auth/verify-email/", link_params(mail.outbox[0]), format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.login().status_code, 200)

    def test_wrong_password_is_still_a_plain_401(self):
        self.register()
        r = self.login(password="nope")
        self.assertEqual(r.status_code, 401)
        self.assertNotEqual(r.data.get("code"), "email_not_verified")

    def test_link_is_single_use_and_tamper_proof(self):
        self.register()
        params = link_params(mail.outbox[0])
        bad = {**params, "token": params["token"][:-3] + "abc"}
        self.assertEqual(self.client.post("/api/auth/verify-email/", bad, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/auth/verify-email/", params, format="json").status_code, 200)
        self.assertEqual(self.client.post("/api/auth/verify-email/", params, format="json").status_code, 400)

    def test_link_of_another_user_does_not_verify_me(self):
        self.register()
        self.register(username="other", email="other@x.com")
        params = link_params(mail.outbox[0])  # belongs to "new"
        User.objects.filter(username="new").update(email_verified=False)
        self.client.post("/api/auth/verify-email/", params, format="json")
        self.assertFalse(User.objects.get(username="other").email_verified)

    def test_resend_is_generic_and_rate_limited_per_address(self):
        self.register()
        mail.outbox.clear()
        for email in ("new@x.com", "nobody@x.com"):
            r = self.client.post("/api/auth/resend-verification/", {"email": email}, format="json")
            self.assertEqual(r.status_code, 200)  # same answer for unknown addresses
        self.assertEqual(len(mail.outbox), 1)
        self.client.post("/api/auth/resend-verification/", {"email": "new@x.com"}, format="json")
        self.assertEqual(len(mail.outbox), 1)  # 60s cooldown

    def test_existing_style_verified_users_keep_working(self):
        org = Organization.objects.create(name="Old")
        make_user("old", org, verified=True)
        self.assertEqual(self.login("old").status_code, 200)

    def test_team_invite_emails_the_new_member_who_must_confirm(self):
        org = Organization.objects.create(name="Team Co")
        admin = make_user("boss", org)
        self.client.force_authenticate(admin)
        r = self.client.post("/api/auth/team/", {
            "username": "mate", "email": "mate@x.com", "password": PW, "role": "agent",
        })
        self.assertEqual(r.status_code, 201)  # free plan allows 2 users, the org has 1
        self.assertEqual(mail.outbox[-1].to, ["mate@x.com"])
        self.assertIn("Team Co", mail.outbox[-1].subject)
        self.client.force_authenticate(None)
        self.assertEqual(self.login("mate").data["code"], "email_not_verified")


class PasswordResetTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.org = Organization.objects.create(name="A")
        self.user = make_user("sara", self.org)

    def test_reset_flow(self):
        self.client.post("/api/auth/forgot-password/", {"email": "sara@x.com"}, format="json")
        self.assertEqual(len(mail.outbox), 1)
        params = link_params(mail.outbox[0])
        r = self.client.post("/api/auth/reset-password/", {**params, "password": "An0ther!pass77"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.post("/api/token/", {"username": "sara", "password": "An0ther!pass77"}, format="json").status_code, 200)
        # link cannot be reused
        r = self.client.post("/api/auth/reset-password/", {**params, "password": "Third!pass1234"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_weak_password_rejected_and_unknown_email_is_silent(self):
        self.client.post("/api/auth/forgot-password/", {"email": "sara@x.com"}, format="json")
        params = link_params(mail.outbox[0])
        r = self.client.post("/api/auth/reset-password/", {**params, "password": "123"}, format="json")
        self.assertEqual(r.status_code, 400)
        mail.outbox.clear()
        r = self.client.post("/api/auth/forgot-password/", {"email": "ghost@x.com"}, format="json")
        self.assertEqual((r.status_code, len(mail.outbox)), (200, 0))

    def test_reset_marks_email_verified(self):
        org = Organization.objects.create(name="B")
        u = make_user("pending", org, verified=False)
        self.client.post("/api/auth/forgot-password/", {"email": u.email}, format="json")
        self.client.post("/api/auth/reset-password/", {**link_params(mail.outbox[0]), "password": "An0ther!pass77"}, format="json")
        u.refresh_from_db()
        self.assertTrue(u.email_verified)

    def test_reset_email_sent_even_if_notifications_off(self):
        self.user.email_notifications = False
        self.user.save()
        self.client.post("/api/auth/forgot-password/", {"email": "sara@x.com"}, format="json")
        self.assertEqual(len(mail.outbox), 1)


@override_settings(GOOGLE_CLIENT_ID="test-client-id")
class GoogleLoginTests(APITestCase):
    def setUp(self):
        cache.clear()

    def google(self, claims=None, **extra):
        claims = claims or {"email": "Ali@Gmail.com", "email_verified": True, "given_name": "Ali", "family_name": "Hassan"}
        with mock.patch("users.google.verify_google_credential", return_value=claims):
            return self.client.post("/api/auth/google/", {"credential": "tok", **extra}, format="json")

    def test_new_google_user_gets_org_admin_role_and_is_verified(self):
        r = self.google(organization_name="Ali Co")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["created"])
        u = User.objects.get(email="ali@gmail.com")
        self.assertEqual((u.role, u.email_verified, u.organization.name), ("admin", True, "Ali Co"))
        self.assertFalse(u.has_usable_password())
        # the returned token really works
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + r.data["access"])
        self.assertEqual(self.client.get("/api/auth/me/").data["email"], "ali@gmail.com")

    def test_existing_user_logs_in_without_duplicate(self):
        org = Organization.objects.create(name="A")
        existing = make_user("ali", org)
        User.objects.filter(pk=existing.pk).update(email="ali@gmail.com")
        r = self.google()
        self.assertFalse(r.data["created"])
        self.assertEqual(User.objects.filter(email="ali@gmail.com").count(), 1)

    def test_preregistered_unverified_account_is_taken_over_by_real_owner(self):
        org = Organization.objects.create(name="Attacker")
        squatter = make_user("squat", org, verified=False)
        User.objects.filter(pk=squatter.pk).update(email="ali@gmail.com")
        self.google()
        squatter.refresh_from_db()
        self.assertTrue(squatter.email_verified)
        self.assertFalse(squatter.check_password(PW))  # attacker's password no longer works

    def test_invalid_credential_rejected(self):
        with mock.patch("users.google.verify_google_credential", side_effect=ValueError("bad")):
            r = self.client.post("/api/auth/google/", {"credential": "x"}, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(User.objects.count(), 0)

    def test_disabled_account_cannot_use_google(self):
        org = Organization.objects.create(name="A")
        u = make_user("ali", org)
        User.objects.filter(pk=u.pk).update(email="ali@gmail.com", is_active=False)
        self.assertEqual(self.google().status_code, 403)

    @override_settings(GOOGLE_CLIENT_ID="")
    def test_unconfigured_returns_503(self):
        self.assertEqual(self.google().status_code, 503)


class ProfilePreferenceTests(APITestCase):
    def test_user_can_set_language_and_notifications_but_not_email_or_role(self):
        org = Organization.objects.create(name="A")
        u = make_user("sara", org)
        self.client.force_authenticate(u)
        r = self.client.patch("/api/auth/me/", {"language": "en", "email_notifications": False,
                                                "email": "evil@x.com", "role": "admin", "email_verified": False}, format="json")
        self.assertEqual(r.status_code, 200)
        u.refresh_from_db()
        self.assertEqual((u.language, u.email_notifications, u.email, u.email_verified), ("en", False, "sara@x.com", True))
