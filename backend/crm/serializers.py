from django.utils import timezone
from rest_framework import serializers

from core.scoping import OrgRelatedFieldsMixin
from .models import Company, Contact, Deal, Note, Task


class _Base(OrgRelatedFieldsMixin, serializers.ModelSerializer):
    class Meta:
        exclude = ["organization"]


class CompanySerializer(_Base):
    class Meta(_Base.Meta):
        model = Company


class ContactSerializer(_Base):
    full_name = serializers.SerializerMethodField()

    class Meta(_Base.Meta):
        model = Contact

    def get_full_name(self, obj):
        return str(obj)


class DealSerializer(_Base):
    class Meta(_Base.Meta):
        model = Deal
        read_only_fields = ["closed_at"]

    def _stamp_close(self, attrs, instance=None):
        stage = attrs.get("stage")
        if stage in ("won", "lost"):
            attrs["closed_at"] = timezone.now()
        elif stage:
            attrs["closed_at"] = None

    def validate(self, attrs):
        attrs = super().validate(attrs)
        self._stamp_close(attrs)
        return attrs


class TaskSerializer(_Base):
    class Meta(_Base.Meta):
        model = Task


class NoteSerializer(_Base):
    author = serializers.CharField(source="owner.username", read_only=True)

    class Meta(_Base.Meta):
        model = Note
