from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from crm.models import Contact, Deal, Task
from leads.models import Lead


class DashboardView(APIView):
    """Headline numbers for the home screen, scoped to the caller's data."""

    def get(self, request):
        user = request.user
        org = user.organization
        leads = Lead.objects.filter(organization=org)
        deals = Deal.objects.filter(organization=org)
        tasks = Task.objects.filter(organization=org)
        contacts = Contact.objects.filter(organization=org)
        if not user.sees_all:
            leads, deals, tasks, contacts = (
                q.filter(owner=user) for q in (leads, deals, tasks, contacts)
            )

        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        won = deals.filter(stage="won")
        closed = deals.filter(stage__in=["won", "lost"]).count()
        open_deals = deals.exclude(stage__in=["won", "lost"])

        return Response({
            "leads_total": leads.count(),
            "contacts_total": contacts.count(),
            "open_deals": open_deals.count(),
            "pipeline_value": open_deals.aggregate(v=Sum("value"))["v"] or 0,
            "revenue_won_total": won.aggregate(v=Sum("value"))["v"] or 0,
            "revenue_won_month": won.filter(closed_at__gte=month_start).aggregate(v=Sum("value"))["v"] or 0,
            "win_rate": round(won.count() / closed * 100, 1) if closed else 0,
            "leads_by_status": list(leads.values("status").annotate(count=Count("id"))),
            "deals_by_stage": list(deals.values("stage").annotate(count=Count("id"), value=Sum("value"))),
            "tasks_overdue": tasks.filter(done=False, due_date__lt=now).count(),
            "tasks_due_today": tasks.filter(done=False, due_date__date=now.date()).count(),
        })
