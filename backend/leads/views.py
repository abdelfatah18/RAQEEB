from django.db import transaction
from rest_framework.decorators import action
from rest_framework.response import Response

from core.scoping import OrgScopedViewSet
from billing.limits import enforce_limit
from crm.models import Contact, Company, Deal
from crm.serializers import ContactSerializer, DealSerializer
from .models import Lead
from .serializers import LeadSerializer


class LeadViewSet(OrgScopedViewSet):
    queryset = Lead.objects.select_related("owner")
    serializer_class = LeadSerializer
    limit_key = "leads"
    notify_kind = "lead"
    search_fields = ["name", "email", "phone", "company_name"]
    ordering_fields = ["created_at", "name", "estimated_value", "status"]

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("source"):
            qs = qs.filter(source=p["source"])
        if p.get("owner"):
            qs = qs.filter(owner_id=p["owner"])
        return qs

    def perform_create(self, serializer):
        super().perform_create(serializer)
        serializer.instance.created_by = self.request.user
        serializer.instance.save(update_fields=["created_by"])

    @action(detail=True, methods=["post"])
    def convert(self, request, pk=None):
        """Turn a lead into a Contact (+ Company) and optionally a Deal."""
        lead = self.get_object()
        if lead.status == "converted":
            return Response({"detail": "Lead already converted."}, status=400)
        org = request.user.organization
        enforce_limit(org, "contacts")
        if request.data.get("create_deal", True):
            enforce_limit(org, "deals")
        with transaction.atomic():
            company = None
            if lead.company_name:
                company, _ = Company.objects.get_or_create(
                    organization=org, name=lead.company_name,
                    defaults={"owner": lead.owner},
                )
            first, _, last = lead.name.partition(" ")
            contact = Contact.objects.create(
                organization=org, company=company, first_name=first, last_name=last,
                email=lead.email, phone=lead.phone, owner=lead.owner,
            )
            deal = None
            if request.data.get("create_deal", True):
                deal = Deal.objects.create(
                    organization=org, title=request.data.get("deal_title") or f"{lead.name} - deal",
                    value=lead.estimated_value, contact=contact, company=company,
                    owner=lead.owner,
                )
            lead.status = "converted"
            lead.save(update_fields=["status", "updated_at"])
        return Response({
            "contact": ContactSerializer(contact, context={"request": request}).data,
            "deal": DealSerializer(deal, context={"request": request}).data if deal else None,
        }, status=201)
