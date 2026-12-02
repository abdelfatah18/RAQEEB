"""Signed, expiring, single-use links for email verification and password reset (no DB table needed)."""
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode


class EmailVerifyTokenGenerator(PasswordResetTokenGenerator):
    key_salt = "users.EmailVerifyTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        # flips as soon as the email is verified (or changed) -> the link stops working
        return f"{user.pk}{user.email}{user.email_verified}{timestamp}"


verify_token = EmailVerifyTokenGenerator()
reset_token = PasswordResetTokenGenerator()  # also invalidated by a password change


def encode_uid(user):
    return urlsafe_base64_encode(force_bytes(user.pk))


def user_from_uid(uid):
    try:
        return get_user_model().objects.get(pk=force_str(urlsafe_base64_decode(uid)))
    except (TypeError, ValueError, OverflowError, get_user_model().DoesNotExist):
        return None
