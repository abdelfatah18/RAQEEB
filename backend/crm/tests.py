from rest_framework.test import APITestCase

from users.models import Organization, User


def make_user(name, org, role="admin"):
    return User.objects.create_user(username=name, email=f"{name}@x.com", password="Str0ng!pass99", organization=org, role=role)


class TenantIsolationTests(APITestCase):
    def setUp(self):
        self.org_a = Organization.objects.create(name="A")
        self.org_b = Organization.objects.create(name="B")
        self.a_admin = make_user("a_admin", self.org_a)
        self.a_agent = make_user("a_agent", self.org_a, role="agent")
        self.b_admin = make_user("b_admin", self.org_b)

    def test_register_creates_org_and_admin(self):
        r = self.client.post("/api/auth/register/", {
            "username": "new", "email": "new@x.com",
            "password": "Str0ng!pass99", "organization_name": "Acme",
        })
        self.assertEqual(r.status_code, 201)
        u = User.objects.get(username="new")
        self.assertEqual(u.role, "admin")
        self.assertEqual(u.organization.name, "Acme")

    def test_requires_auth(self):
        self.assertEqual(self.client.get("/api/leads/").status_code, 401)

    def test_other_org_cannot_see_leads(self):
        self.client.force_authenticate(self.a_admin)
        lead = self.client.post("/api/leads/", {"name": "Ali"}).data
        self.client.force_authenticate(self.b_admin)
        self.assertEqual(self.client.get("/api/leads/").data["count"], 0)
        self.assertEqual(self.client.get(f"/api/leads/{lead['id']}/").status_code, 404)

    def test_agent_sees_only_own_leads(self):
        self.client.force_authenticate(self.a_admin)
        self.client.post("/api/leads/", {"name": "Admin lead"})
        self.client.force_authenticate(self.a_agent)
        self.client.post("/api/leads/", {"name": "Agent lead"})
        self.assertEqual(self.client.get("/api/leads/").data["count"], 1)
        self.client.force_authenticate(self.a_admin)
        self.assertEqual(self.client.get("/api/leads/").data["count"], 2)

    def test_convert_lead(self):
        self.client.force_authenticate(self.a_admin)
        lead = self.client.post("/api/leads/", {
            "name": "Sara Hassan", "company_name": "Nile Co", "estimated_value": "5000",
        }).data
        r = self.client.post(f"/api/leads/{lead['id']}/convert/", {}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["deal"]["value"], "5000.00")
        self.assertEqual(self.client.post(f"/api/leads/{lead['id']}/convert/", {}, format="json").status_code, 400)

    def test_deal_won_sets_closed_at_and_dashboard(self):
        self.client.force_authenticate(self.a_admin)
        d = self.client.post("/api/deals/", {"title": "D", "value": "100"}).data
        r = self.client.patch(f"/api/deals/{d['id']}/", {"stage": "won"}, format="json")
        self.assertIsNotNone(r.data["closed_at"])
        stats = self.client.get("/api/dashboard/").data
        self.assertEqual(float(stats["revenue_won_total"]), 100.0)

    def test_cannot_attach_foreign_org_contact(self):
        self.client.force_authenticate(self.b_admin)
        c = self.client.post("/api/contacts/", {"first_name": "Z"}).data
        self.client.force_authenticate(self.a_admin)
        r = self.client.post("/api/deals/", {"title": "X", "contact": c["id"]})
        self.assertEqual(r.status_code, 400)

    def test_team_admin_only(self):
        self.client.force_authenticate(self.a_agent)
        self.assertEqual(self.client.get("/api/auth/team/").status_code, 403)
        self.client.force_authenticate(self.a_admin)
        self.assertEqual(self.client.get("/api/auth/team/").status_code, 200)
