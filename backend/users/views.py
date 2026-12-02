import re
import logging
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import viewsets
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.generics import CreateAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from google.auth.transport import requests as g_requests
from google.oauth2 import id_token
from . import google
from .mailing import send_reset_email, send_verification_email
from .models import Organization
from .tokens import reset_token, user_from_uid, verify_token

from .permissions import IsOrgAdmin
from .serializers import (
    OrganizationSerializer,
    RegisterSerializer,
    TeamMemberSerializer,
    UserSerializer,
)


User = get_user_model()
logger = logging.getLogger(__name__)
GENERIC_OK = {"detail": "If that address is registered, we sent it an email."}
COOLDOWN_SECONDS = 60


def _cooldown(kind, email):
    """One email per address per minute, so nobody can use us to mail-bomb a victim."""
    key = f"mailcool:{kind}:{email.lower()}"
    if cache.get(key):
        return True
    cache.set(key, 1, COOLDOWN_SECONDS)
    return False


class RegisterView(CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def perform_create(self, serializer):
        user = serializer.save()
        send_verification_email(user)


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)  # wrong password / inactive account -> 401
        if not self.user.email_verified:
            raise AuthenticationFailed(
                {"detail": "Please confirm your email first. Check your inbox.", "code": "email_not_verified"}
            )
        return data


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "email"

    def post(self, request):
        user = user_from_uid(str(request.data.get("uid", "")))
        if user is None or not verify_token.check_token(user, str(request.data.get("token", ""))):
            return Response({"detail": "This link is invalid or expired.", "code": "invalid_token"}, status=400)
        user.email_verified = True
        user.save(update_fields=["email_verified"])
        return Response({"detail": "Email confirmed."})


class ResendVerificationView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "email"

    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        if email and not _cooldown("verify", email):
            user = User.objects.filter(email__iexact=email, is_active=True, email_verified=False).first()
            if user:
                send_verification_email(user)
        return Response(GENERIC_OK)  # same answer whether or not the address exists


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "email"

    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        if email and not _cooldown("reset", email):
            user = User.objects.filter(email__iexact=email, is_active=True).first()
            if user:
                send_reset_email(user)
        return Response(GENERIC_OK)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "email"

    def post(self, request):
        user = user_from_uid(str(request.data.get("uid", "")))
        if user is None or not reset_token.check_token(user, str(request.data.get("token", ""))):
            return Response({"detail": "This link is invalid or expired.", "code": "invalid_token"}, status=400)
        password = str(request.data.get("password", ""))
        try:
            validate_password(password, user)
        except DjangoValidationError as e:
            return Response({"detail": " ".join(e.messages)}, status=400)
        user.set_password(password)
        user.email_verified = True  # they just proved they control the inbox
        user.save()
        return Response({"detail": "Password changed. You can log in now."})


def _unique_username(email):
    base = (re.sub(r"[^a-z0-9._-]", "", email.split("@")[0].lower()) or "user")[:30]
    name, n = base, 1
    while User.objects.filter(username=name).exists():
        n += 1
        name = f"{base}{n}"
    return name


class GoogleLoginView(APIView):
    """Sign in / sign up with a Google ID token. Google has already verified the email address."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        if not settings.GOOGLE_CLIENT_ID:
            return Response({"detail": "Google sign-in is not configured.", "code": "google_unavailable"}, status=503)
        try:
            info = google.verify_google_credential(str(request.data.get("credential", "")))
        except Exception as exc:
            logger.warning(
                "Google sign-in verification failed: %s: %s",
                type(exc).__name__,
                str(exc)[:300],
            )
            return Response({"detail": "Invalid Google sign-in."}, status=401)

        email = info["email"].strip().lower()
        created = False
        with transaction.atomic():
            user = User.objects.select_for_update().filter(email__iexact=email).first()
            if user is None:
                org_name = str(request.data.get("organization_name", "")).strip()[:255] or (
                    f"{info.get('given_name') or email.split('@')[0]} Workspace"
                )
                lang = "en" if request.data.get("language") == "en" else "ar"
                user = User(
                    username=_unique_username(email), email=email, role="admin", language=lang,
                    first_name=(info.get("given_name") or "")[:150], last_name=(info.get("family_name") or "")[:150],
                    organization=Organization.objects.create(name=org_name), email_verified=True,
                )
                user.set_unusable_password()
                user.save()
                created = True
            else:
                if not user.is_active:
                    return Response({"detail": "This account is disabled."}, status=403)
                if not user.email_verified:
                    # Someone may have pre-registered this address with a password they chose.
                    # The real owner just proved the address via Google, so cut that password off.
                    user.set_unusable_password()
                    user.email_verified = True
                    user.save()
        refresh = RefreshToken.for_user(user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh), "created": created})


class MeView(RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class OrganizationView(RetrieveUpdateAPIView):
    serializer_class = OrganizationSerializer

    def get_permissions(self):
        return [IsOrgAdmin()] if self.request.method != "GET" else super().get_permissions()

    def get_object(self):
        return self.request.user.organization


class TeamViewSet(viewsets.ModelViewSet):
    """Admin-only team management, scoped to the caller's organization."""

    serializer_class = TeamMemberSerializer
    permission_classes = [IsOrgAdmin]
    search_fields = ["username", "email", "first_name", "last_name"]

    def get_queryset(self):
        return self.request.user.organization.members.order_by("id")

    def perform_create(self, serializer):
        from billing.limits import enforce_limit

        enforce_limit(self.request.user.organization, "users")
        user = serializer.save()
        send_verification_email(user, invited_by=self.request.user)

    def perform_destroy(self, instance):
        # deactivate instead of deleting so the history of leads/deals stays intact
        instance.is_active = False
        instance.save(update_fields=["is_active"])
