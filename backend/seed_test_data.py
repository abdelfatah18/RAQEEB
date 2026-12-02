
from datetime import timedelta

from django.apps import apps
from django.db import transaction
from django.utils import timezone


Organization = apps.get_model("users", "Organization")
User = apps.get_model("users", "User")
Lead = apps.get_model("leads", "Lead")

Company = apps.get_model("crm", "Company")
Contact = apps.get_model("crm", "Contact")
Deal = apps.get_model("crm", "Deal")
Task = apps.get_model("crm", "Task")
Note = apps.get_model("crm", "Note")


lead_statuses = [
    "new", "contacted", "qualified", "lost", "converted"
]

lead_sources = [
    "website", "referral", "social", "ads", "cold", "other"
]

deal_stages = [
    "prospecting", "qualification", "proposal",
    "negotiation", "won", "lost"
]

note_kinds = ["note", "call", "meeting", "email"]

created_counts = {
    "Lead": 0,
    "Company": 0,
    "Contact": 0,
    "Deal": 0,
    "Task": 0,
    "Note": 0,
}

existing_counts = {
    key: 0 for key in created_counts
}


@transaction.atomic
def seed():

    organizations = list(
        Organization.objects.order_by("id")[:2]
    )

    if len(organizations) != 2:
        raise Exception(
            "Expected exactly two existing organizations."
        )

    now = timezone.now()

    for org_index, org in enumerate(organizations):

        admin = User.objects.filter(
            organization=org,
            role="admin",
            is_active=True
        ).first()

        if admin is None:
            raise Exception(
                f"No active admin found for organization {org.name}"
            )

        print(f"\nSeeding organization: {org.name}")

        # 1. Companies: 5 per organization
        companies = []

        for i in range(1, 6):
            company_name = f"Demo {org.slug.upper()} Company {i:02d}"

            company, created = Company.objects.get_or_create(
                organization=org,
                name=company_name,
                defaults={
                    "owner": admin,
                    "website": f"https://company{i}.example.com",
                    "industry": [
                        "Technology",
                        "Retail",
                        "Healthcare",
                        "Education",
                        "Logistics",
                    ][i - 1],
                    "phone": f"+201000000{i:03d}",
                    "address": "Demo address, Cairo, Egypt",
                }
            )

            companies.append(company)

            key = "Company"
            if created:
                created_counts[key] += 1
            else:
                existing_counts[key] += 1

        # 2. Leads: 15 per organization
        leads = []

        for i in range(1, 16):
            email = (
                f"lead{i:02d}@{org.slug}.demo.invalid"
            )

            lead, created = Lead.objects.get_or_create(
                organization=org,
                email=email,
                defaults={
                    "name": f"Demo {org.name} Lead {i:02d}",
                    "phone": f"+20110000{i:04d}",
                    "company_name": companies[(i - 1) % 5].name,
                    "status": lead_statuses[(i - 1) % len(lead_statuses)],
                    "source": lead_sources[(i - 1) % len(lead_sources)],
                    "estimated_value": 5000 + (i * 2500),
                    "notes": "Synthetic test data for CRM testing.",
                    "owner": admin,
                    "created_by": admin,
                }
            )

            leads.append(lead)

            key = "Lead"
            if created:
                created_counts[key] += 1
            else:
                existing_counts[key] += 1

        # 3. Contacts: 7 in first organization, 8 in second
        contact_count = 7 if org_index == 0 else 8
        contacts = []

        for i in range(1, contact_count + 1):
            email = (
                f"contact{i:02d}@{org.slug}.demo.invalid"
            )

            contact, created = Contact.objects.get_or_create(
                organization=org,
                email=email,
                defaults={
                    "owner": admin,
                    "company": companies[(i - 1) % 5],
                    "first_name": f"Contact{i:02d}",
                    "last_name": org.name.title(),
                    "phone": f"+20120000{i:04d}",
                    "job_title": [
                        "CEO", "Sales Manager",
                        "Marketing Manager", "Accountant"
                    ][(i - 1) % 4],
                }
            )

            contacts.append(contact)

            key = "Contact"
            if created:
                created_counts[key] += 1
            else:
                existing_counts[key] += 1

        # 4. Deals: 7 in first organization, 8 in second
        deals = []

        for i in range(1, contact_count + 1):
            contact = contacts[(i - 1) % len(contacts)]

            deal, created = Deal.objects.get_or_create(
                organization=org,
                title=f"Demo {org.slug.upper()} Deal {i:02d}",
                defaults={
                    "owner": admin,
                    "value": 10000 + (i * 5000),
                    "currency": "EGP",
                    "stage": deal_stages[
                        (i - 1) % len(deal_stages)
                    ],
                    "contact": contact,
                    "company": contact.company,
                    "expected_close_date": (
                        timezone.localdate()
                        + timedelta(days=15 + i * 3)
                    ),
                }
            )

            deals.append(deal)

            key = "Deal"
            if created:
                created_counts[key] += 1
            else:
                existing_counts[key] += 1

        # 5. Tasks: 10 per organization
        for i in range(1, 11):
            task, created = Task.objects.get_or_create(
                organization=org,
                title=f"Demo {org.slug.upper()} Task {i:02d}",
                defaults={
                    "owner": admin,
                    "description": (
                        "Synthetic CRM task for testing workflows."
                    ),
                    "due_date": now + timedelta(days=i - 4),
                    "done": i % 4 == 0,
                    "lead": leads[(i - 1) % len(leads)],
                    "contact": contacts[(i - 1) % len(contacts)],
                    "deal": deals[(i - 1) % len(deals)],
                }
            )

            key = "Task"
            if created:
                created_counts[key] += 1
            else:
                existing_counts[key] += 1

        # 6. Notes: 7 in first organization, 8 in second
        for i in range(1, contact_count + 1):
            body = (
                f"Demo note {i:02d} for {org.name}. "
                "Synthetic data for CRM testing."
            )

            note, created = Note.objects.get_or_create(
                organization=org,
                body=body,
                defaults={
                    "owner": admin,
                    "kind": note_kinds[
                        (i - 1) % len(note_kinds)
                    ],
                    "lead": leads[(i - 1) % len(leads)],
                    "contact": contacts[(i - 1) % len(contacts)],
                    "deal": deals[(i - 1) % len(deals)],
                }
            )

            key = "Note"
            if created:
                created_counts[key] += 1
            else:
                existing_counts[key] += 1

    print("\n========== SEED SUMMARY ==========")

    for model_name in created_counts:
        print(
            f"{model_name}: "
            f"created={created_counts[model_name]}, "
            f"already_existing={existing_counts[model_name]}"
        )

    print("\n========== DATABASE TOTALS ==========")

    for model_name, Model in [
        ("Lead", Lead),
        ("Company", Company),
        ("Contact", Contact),
        ("Deal", Deal),
        ("Task", Task),
        ("Note", Note),
    ]:
        print(f"{model_name}: {Model.objects.count()}")

    print("\nTest data seeding completed successfully.")


seed()
