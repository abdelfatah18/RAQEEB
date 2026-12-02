import csv
import io
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase

from billing.plans import PLANS
from crm.models import Company, Contact, Deal
from leads.models import Lead
from users.models import Organization, User


def make_user(name, org, role="admin"):
    return User.objects.create_user(
        username=name, email=f"{name}@x.com", password="Str0ng!pass99", organization=org, role=role
    )


def upload(text, name="data.csv"):
    return SimpleUploadedFile(name, text.encode("utf-8-sig"), content_type="text/csv")


class ImportExportTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="A")
        self.admin = make_user("admin", self.org)
        self.agent = make_user("agent", self.org, role="agent")
        self.client.force_authenticate(self.admin)

    def post_import(self, resource, text, **extra):
        return self.client.post(f"/api/import/{resource}/", {"file": upload(text), **extra}, format="multipart")

    # ---- import --------------------------------------------------------
    def test_import_leads_english_headers(self):
        r = self.post_import("leads", "Name,Email,Phone,Status,Source,Estimated Value\nAli,a@x.com,0100,qualified,referral,1500\nSara,s@x.com,,new,website,\n")
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.data["created"], r.data["error_count"]), (2, 0))
        lead = Lead.objects.get(email="a@x.com")
        self.assertEqual((lead.organization, lead.owner, lead.created_by), (self.org, self.admin, self.admin))
        self.assertEqual(lead.status, "qualified")
        self.assertEqual(float(lead.estimated_value), 1500.0)

    def test_import_arabic_headers_and_values(self):
        r = self.post_import("leads", "الاسم;البريد;الحالة;المصدر;القيمة\nسارة علي;s@x.com;مؤهل;ترشيح;٢٬٠٠٠\n")
        self.assertEqual(r.data["created"], 1)
        lead = Lead.objects.get(email="s@x.com")
        self.assertEqual((lead.status, lead.source, float(lead.estimated_value)), ("qualified", "referral", 2000.0))

    def test_bad_rows_reported_with_row_numbers_and_good_rows_imported(self):
        r = self.post_import("leads", "name,email,status\nGood,g@x.com,new\n,nobody@x.com,new\nBadMail,not-an-email,new\nBadStatus,b@x.com,weird\n")
        self.assertEqual(r.data["created"], 1)
        self.assertEqual(sorted(e["row"] for e in r.data["errors"]), [3, 4, 5])

    def test_duplicates_skipped_in_file_and_against_existing(self):
        Lead.objects.create(organization=self.org, name="Old", email="dup@x.com", owner=self.admin)
        r = self.post_import("leads", "name,email\nNew,DUP@x.com\nA,a@x.com\nB,a@x.com\n")
        self.assertEqual((r.data["created"], r.data["skipped"]), (1, 2))

    def test_dry_run_creates_nothing(self):
        r = self.post_import("leads", "name,email\nA,a@x.com\n", dry_run="true")
        self.assertEqual((r.data["created"], r.data["dry_run"]), (1, True))
        self.assertEqual(Lead.objects.count(), 0)

    def test_missing_required_column(self):
        r = self.post_import("leads", "email,phone\na@x.com,1\n")
        self.assertEqual(r.status_code, 400)
        self.assertIn("name", r.data["detail"])

    def test_plan_limit_stops_import(self):
        with mock.patch.dict(PLANS["free"]["limits"], {"leads": 2}):
            r = self.post_import("leads", "name\nA\nB\nC\nD\n")
        self.assertEqual(r.data["created"], 2)
        self.assertEqual(Lead.objects.count(), 2)
        self.assertTrue(any("Plan limit" in e["error"] for e in r.data["errors"]))

    def test_import_contacts_links_company(self):
        r = self.post_import("contacts", "name,email,company\nSara Hassan,s@x.com,Nile Co\nOmar,o@x.com,nile co\n")
        self.assertEqual(r.data["created"], 2)
        self.assertEqual(Company.objects.filter(organization=self.org).count(), 1)
        c = Contact.objects.get(email="s@x.com")
        self.assertEqual((c.first_name, c.last_name, c.company.name), ("Sara", "Hassan", "Nile Co"))

    def test_import_deals_sets_closed_at_and_links_contact(self):
        Contact.objects.create(organization=self.org, first_name="Sara", email="s@x.com", owner=self.admin)
        r = self.post_import("deals", "title,value,stage,contact email\nBig,5000,won,s@x.com\n")
        self.assertEqual(r.data["created"], 1)
        d = Deal.objects.get(title="Big")
        self.assertIsNotNone(d.closed_at)
        self.assertEqual(d.contact.email, "s@x.com")

    def test_rejects_bad_file_type_and_missing_file(self):
        r = self.client.post("/api/import/leads/", {"file": SimpleUploadedFile("x.exe", b"hi")}, format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.client.post("/api/import/leads/", {}, format="multipart").status_code, 400)

    def test_unknown_resource_404(self):
        self.assertEqual(self.client.get("/api/export/users/").status_code, 404)

    def test_template_download(self):
        r = self.client.get("/api/import/leads/template/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"name,email,phone", r.content)

    # ---- export --------------------------------------------------------
    def test_export_only_own_org_and_round_trips(self):
        other = Organization.objects.create(name="B")
        Lead.objects.create(organization=other, name="Foreign", owner=make_user("b", other))
        self.post_import("leads", "name,email,estimated value\nAli,a@x.com,10\n")
        r = self.client.get("/api/export/leads/?type=csv")
        self.assertEqual(r.status_code, 200)
        text = r.content.decode("utf-8-sig")
        self.assertIn("Ali", text)
        self.assertNotIn("Foreign", text)
        rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(rows[0]["email"], "a@x.com")

    def test_export_neutralises_formula_injection(self):
        Lead.objects.create(organization=self.org, name="=HYPERLINK(\"http://evil\")", owner=self.admin)
        text = self.client.get("/api/export/leads/").content.decode("utf-8-sig")
        self.assertIn("'=HYPERLINK", text)

    def test_export_xlsx(self):
        Lead.objects.create(organization=self.org, name="Ali", owner=self.admin)
        r = self.client.get("/api/export/leads/?type=xlsx")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b"PK"))  # xlsx is a zip

    def test_agent_cannot_export_but_can_import_own(self):
        self.client.force_authenticate(self.agent)
        self.assertEqual(self.client.get("/api/export/leads/").status_code, 403)
        r = self.post_import("leads", "name\nMine\n")
        self.assertEqual(r.data["created"], 1)
        self.assertEqual(Lead.objects.get(name="Mine").owner, self.agent)
