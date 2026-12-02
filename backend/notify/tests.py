from datetime import timedelta
from io import StringIO

from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from billing.models import Payment, Subscription
from billing.services import activate_payment
from crm.models import Deal, Task
from notify import emails, events
from users.models import Organization, User

PW = "Str0ng!pass99"


def make_user(name, org, role="agent", **extra):
    extra.setdefault("email_verified", True)
    return User.objects.create_user(username=name, email=f"{name}@x.com", password=PW, organization=org, role=role, **extra)


def recipients():
    return sorted(m.to[0] for m in mail.outbox)


class NotificationRuleTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="A")
        self.boss = make_user("boss", self.org, role="admin")
        self.boss2 = make_user("boss2", self.org, role="admin")
        self.agent = make_user("agent", self.org)
        self.client.force_authenticate(self.boss)

    # ---- assignment -----------------------------------------------------
    def test_lead_assigned_to_someone_else_emails_only_that_person(self):
        r = self.client.post("/api/leads/", {"name": "Hot Lead", "owner": self.agent.id}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(recipients(), ["agent@x.com"])
        self.assertIn("Hot Lead", mail.outbox[0].subject)

    def test_own_lead_sends_nothing(self):
        self.client.post("/api/leads/", {"name": "Mine"}, format="json")
        self.assertEqual(mail.outbox, [])

    def test_reassigning_notifies_new_owner_once(self):
        lead = self.client.post("/api/leads/", {"name": "L"}, format="json").data
        self.client.patch(f"/api/leads/{lead['id']}/", {"owner": self.agent.id}, format="json")
        self.client.patch(f"/api/leads/{lead['id']}/", {"notes": "edit"}, format="json")  # no owner change
        self.assertEqual(recipients(), ["agent@x.com"])

    def test_task_assignment(self):
        self.client.post("/api/tasks/", {"title": "Call Omar", "owner": self.agent.id}, format="json")
        self.assertEqual(recipients(), ["agent@x.com"])

    def test_unverified_or_opted_out_users_get_no_product_emails(self):
        self.agent.email_notifications = False
        self.agent.save()
        self.client.post("/api/leads/", {"name": "X", "owner": self.agent.id}, format="json")
        pending = make_user("pending", self.org, email_verified=False)
        self.client.post("/api/leads/", {"name": "Y", "owner": pending.id}, format="json")
        self.assertEqual(mail.outbox, [])

    def test_never_emails_an_owner_from_another_org(self):
        other = Organization.objects.create(name="B")
        stranger = make_user("stranger", other)
        lead = self.client.post("/api/leads/", {"name": "Z"}, format="json")
        from leads.models import Lead

        obj = Lead.objects.get(pk=lead.data["id"])
        obj.owner = stranger  # corrupted data must still not leak across tenants
        events.assigned(obj, "lead", self.boss)
        self.assertEqual(mail.outbox, [])

    # ---- deals ----------------------------------------------------------
    def test_deal_won_tells_owner_and_other_admins_but_not_the_actor(self):
        deal = Deal.objects.create(organization=self.org, title="Big", value=5000, owner=self.agent)
        self.client.patch(f"/api/deals/{deal.id}/", {"stage": "won"}, format="json")
        self.assertEqual(recipients(), ["agent@x.com", "boss2@x.com"])
        self.assertIn("Big", mail.outbox[0].subject)

    def test_deal_lost_tells_only_the_owner(self):
        deal = Deal.objects.create(organization=self.org, title="Gone", value=1, owner=self.agent)
        self.client.patch(f"/api/deals/{deal.id}/", {"stage": "lost"}, format="json")
        self.assertEqual(recipients(), ["agent@x.com"])

    def test_other_stage_moves_are_silent(self):
        deal = Deal.objects.create(organization=self.org, title="Quiet", value=1, owner=self.agent)
        self.client.patch(f"/api/deals/{deal.id}/", {"stage": "proposal"}, format="json")
        self.assertEqual(mail.outbox, [])

    # ---- billing --------------------------------------------------------
    def test_payment_confirmation_goes_to_admins_only(self):
        p = Payment.objects.create(organization=self.org, plan="pro", amount_cents=49900)
        activate_payment(p.pk)
        activate_payment(p.pk)  # webhook retry must not email twice
        self.assertEqual(recipients(), ["boss2@x.com", "boss@x.com"])

    # ---- safety ---------------------------------------------------------
    def test_user_controlled_text_cannot_inject_headers_or_html(self):
        evil = 'Lead\nBcc: attacker@evil.com <script>alert(1)</script>'
        self.client.post("/api/leads/", {"name": evil, "owner": self.agent.id}, format="json")
        msg = mail.outbox[0]
        self.assertNotIn("\n", msg.subject)
        self.assertEqual(msg.bcc, [])
        html = msg.alternatives[0][0]
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_english_user_gets_english_email(self):
        self.agent.language = "en"
        self.agent.save()
        self.client.post("/api/leads/", {"name": "Lead", "owner": self.agent.id}, format="json")
        self.assertIn("assigned", mail.outbox[0].subject)

    def test_every_template_renders_in_both_languages(self):
        ctx = dict(title="T", actor="A", url="http://x", value="1 EGP", plan="pro", until="2026-12-01",
                   days=2, overdue=1, today=2, org="O")
        for kind in emails.T:
            for lang in ("ar", "en"):
                subject, text, html = emails.render(kind, lang, self.agent, **ctx)
                self.assertTrue(subject and text and html)
                self.assertNotIn("{", subject + text)  # no unfilled placeholders


class ReminderCommandTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="A")
        self.boss = make_user("boss", self.org, role="admin")
        self.agent = make_user("agent", self.org)
        self.idle = make_user("idle", self.org)

    def run_cmd(self):
        call_command("send_reminders", stdout=StringIO())

    def test_task_digest_only_to_owners_with_due_tasks(self):
        Task.objects.create(organization=self.org, title="Late", owner=self.agent, due_date=timezone.now() - timedelta(days=1))
        self.run_cmd()
        self.assertEqual(recipients(), ["agent@x.com"])

    def test_done_or_future_tasks_do_not_trigger(self):
        Task.objects.create(organization=self.org, title="Done", owner=self.agent, done=True, due_date=timezone.now() - timedelta(days=1))
        Task.objects.create(organization=self.org, title="Later", owner=self.agent, due_date=timezone.now() + timedelta(days=5))
        self.run_cmd()
        self.assertEqual(mail.outbox, [])

    def test_subscription_expiring_soon_warns_admins(self):
        Subscription.objects.create(organization=self.org, plan="pro", current_period_end=timezone.now() + timedelta(days=2))
        self.run_cmd()
        self.assertEqual(recipients(), ["boss@x.com"])
        self.assertIn("2", mail.outbox[0].subject)

    def test_far_future_subscription_is_silent(self):
        Subscription.objects.create(organization=self.org, plan="pro", current_period_end=timezone.now() + timedelta(days=20))
        self.run_cmd()
        self.assertEqual(mail.outbox, [])
