"""Shared multi-tenant helpers: every query is limited to the caller's organization."""
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied


class OrgScopedViewSet(viewsets.ModelViewSet):
    # name of the field that decides which records an agent may see
    owner_field = "owner"
    notify_kind = None  # "lead" | "deal" | "task": email the new owner when a record is assigned to them
    limit_key = None  # "leads" | "contacts" | "deals": enforced against the plan on create

    def get_queryset(self):
        user = self.request.user
        if not user.organization_id:
            raise PermissionDenied("User has no organization.")
        qs = self.queryset.filter(organization=user.organization)
        if not user.sees_all and self.owner_field:
            qs = qs.filter(**{self.owner_field: user})
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        if self.limit_key:
            from billing.limits import enforce_limit

            enforce_limit(user.organization, self.limit_key)
        extra = {"organization": user.organization}
        if self.owner_field and "owner" not in serializer.validated_data:
            extra[self.owner_field] = user
        obj = serializer.save(**extra)
        self.after_create(obj)

    def after_create(self, obj):
        if self.notify_kind:
            from notify import events

            events.assigned(obj, self.notify_kind, self.request.user)

    def perform_update(self, serializer):
        old_owner = serializer.instance.owner_id
        obj = serializer.save()
        if self.notify_kind and obj.owner_id and obj.owner_id != old_owner:
            from notify import events

            events.assigned(obj, self.notify_kind, self.request.user)


class OrgRelatedFieldsMixin:
    """Reject foreign keys that point into another organization."""

    def validate(self, attrs):
        org = self.context["request"].user.organization
        for name, value in attrs.items():
            if hasattr(value, "organization_id") and value.organization_id != org.id:
                raise serializers_error(name)
            if name in ("owner", "assignee") and value is not None and value.organization_id != org.id:
                raise serializers_error(name)
        return attrs


def serializers_error(field):
    from rest_framework.exceptions import ValidationError

    return ValidationError({field: "Not found in your organization."})
