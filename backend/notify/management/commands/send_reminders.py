"""Run once a day (e.g. 9 AM): task digests to owners + 'plan ends soon' to org admins.

Windows Task Scheduler:  python manage.py send_reminders        Linux cron: 0 9 * * *  ...
"""
import math
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from billing.models import Subscription
from crm.models import Task
from notify import events, service
from users.models import User


class Command(BaseCommand):
    help = "Send daily task digests and subscription-expiry reminders."

    def handle(self, *args, **options):
        now = timezone.now()
        today = timezone.localdate()
        sent = 0

        owner_ids = (
            Task.objects.filter(done=False, due_date__isnull=False, owner__isnull=False)
            .filter(due_date__date__lte=today)
            .values_list("owner", flat=True).distinct()
        )
        for user in User.objects.filter(pk__in=owner_ids, is_active=True):
            mine = Task.objects.filter(owner=user, done=False, due_date__isnull=False)
            overdue = mine.filter(due_date__lt=now).count()
            due_today = mine.filter(due_date__date=today, due_date__gte=now).count()
            if overdue or due_today:
                sent += service.send(user, "task_digest", overdue=overdue, today=due_today,
                                     url=f"{settings.FRONTEND_URL}/tasks")

        for sub in Subscription.objects.filter(
            current_period_end__gt=now, current_period_end__lte=now + timedelta(days=3)
        ).select_related("organization"):
            days = max(1, math.ceil((sub.current_period_end - now).total_seconds() / 86400))
            for admin in events.org_admins(sub.organization):
                sent += service.send(admin, "plan_expiring", plan=sub.plan, days=days,
                                     url=f"{settings.FRONTEND_URL}/billing")
        self.stdout.write(f"Sent {sent} reminder email(s).")
