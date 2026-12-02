from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    ForgotPasswordView, GoogleLoginView, MeView, OrganizationView, RegisterView,
    ResendVerificationView, ResetPasswordView, TeamViewSet, VerifyEmailView,
)

router = DefaultRouter()
router.register("team", TeamViewSet, basename="team")

urlpatterns = [
    path("register/", RegisterView.as_view()),
    path("verify-email/", VerifyEmailView.as_view()),
    path("resend-verification/", ResendVerificationView.as_view()),
    path("forgot-password/", ForgotPasswordView.as_view()),
    path("reset-password/", ResetPasswordView.as_view()),
    path("google/", GoogleLoginView.as_view()),
    path("me/", MeView.as_view()),
    path("organization/", OrganizationView.as_view()),
] + router.urls
