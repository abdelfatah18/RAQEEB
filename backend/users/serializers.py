from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from .models import Organization

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """Sign-up creates a new organization and makes the user its admin."""

    password = serializers.CharField(write_only=True, validators=[validate_password])
    organization_name = serializers.CharField(write_only=True, max_length=255)

    class Meta:
        model = User
        fields = ("username", "email", "password", "organization_name", "language")
        extra_kwargs = {"language": {"required": False}}

    @transaction.atomic
    def create(self, validated_data):
        org = Organization.objects.create(name=validated_data.pop("organization_name"))
        return User.objects.create_user(
            organization=org, role="admin", **validated_data
        )


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ("id", "name", "slug", "plan")
        read_only_fields = ("slug", "plan")


class UserSerializer(serializers.ModelSerializer):
    organization = OrganizationSerializer(read_only=True)

    class Meta:
        model = User
        fields = (
            "id", "username", "email", "first_name", "last_name", "role", "organization",
            "email_verified", "language", "email_notifications",
        )
        read_only_fields = ("email", "role", "organization", "email_verified")


class TeamMemberSerializer(serializers.ModelSerializer):
    """Admin adds a teammate to their own organization."""

    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "role", "password", "is_active")
        read_only_fields = ("id",)

    def create(self, validated_data):
        return User.objects.create_user(
            organization=self.context["request"].user.organization, **validated_data
        )

    def update(self, instance, validated_data):
        pw = validated_data.pop("password", None)
        for k, v in validated_data.items():
            setattr(instance, k, v)
        if pw:
            instance.set_password(pw)
        instance.save()
        return instance
