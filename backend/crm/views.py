from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response

from core.scoping import OrgScopedViewSet
from .models import Company, Contact, Deal, Note, Task
from .serializers import (
    CompanySerializer, ContactSerializer, DealSerializer, NoteSerializer, TaskSerializer,
)


class CompanyViewSet(OrgScopedViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    search_fields = ["name", "industry", "website"]


class ContactViewSet(OrgScopedViewSet):
    queryset = Contact.objects.select_related("company")
    serializer_class = ContactSerializer
    limit_key = "contacts"
    search_fields = ["first_name", "last_name", "email", "phone", "company__name"]


class DealViewSet(OrgScopedViewSet):
    queryset = Deal.objects.select_related("contact", "company")
    serializer_class = DealSerializer
    limit_key = "deals"
    notify_kind = "deal"
    search_fields = ["title", "contact__first_name", "company__name"]
    ordering_fields = ["created_at", "value", "expected_close_date"]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get("stage"):
            qs = qs.filter(stage=self.request.query_params["stage"])
        return qs

    def perform_update(self, serializer):
        old_stage = serializer.instance.stage
        super().perform_update(serializer)
        deal = serializer.instance
        if deal.stage != old_stage:
            from notify import events

            events.deal_stage_changed(deal, self.request.user)

    @action(detail=False, methods=["get"])
    def board(self, request):
        """Kanban payload: deals grouped by stage with totals."""
        qs = self.get_queryset()
        board = []
        for key, label in Deal.STAGE_CHOICES:
            deals = qs.filter(stage=key)
            board.append({
                "stage": key,
                "label": label,
                "count": deals.count(),
                "total_value": sum(d.value for d in deals),
                "deals": DealSerializer(deals, many=True, context={"request": request}).data,
            })
        return Response(board)


class TaskViewSet(OrgScopedViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    notify_kind = "task"
    search_fields = ["title", "description"]

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        if p.get("done") in ("true", "false"):
            qs = qs.filter(done=p["done"] == "true")
        if p.get("overdue") == "true":
            qs = qs.filter(done=False, due_date__lt=timezone.now())
        for rel in ("lead", "contact", "deal"):
            if p.get(rel):
                qs = qs.filter(**{f"{rel}_id": p[rel]})
        return qs


class NoteViewSet(OrgScopedViewSet):
    queryset = Note.objects.select_related("owner")
    serializer_class = NoteSerializer
    search_fields = ["body"]

    def get_queryset(self):
        qs = super().get_queryset()
        for rel in ("lead", "contact", "deal"):
            if self.request.query_params.get(rel):
                qs = qs.filter(**{f"{rel}_id": self.request.query_params[rel]})
        return qs
