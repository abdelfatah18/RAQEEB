from rest_framework import serializers

from core.scoping import OrgRelatedFieldsMixin
from .models import Lead


class LeadSerializer(OrgRelatedFieldsMixin, serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = Lead
        exclude = ["organization"]
        read_only_fields = ["created_by", "ai_score", "ai_score_reason", "ai_scored_at"]
