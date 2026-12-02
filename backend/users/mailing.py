from django.conf import settings

from notify import service
from .tokens import encode_uid, verify_token, reset_token


def send_verification_email(user, invited_by=None):
    url = f"{settings.FRONTEND_URL}/verify-email?uid={encode_uid(user)}&token={verify_token.make_token(user)}"
    if invited_by is not None:
        return service.send(user, "invited", url=url, org=user.organization.name if user.organization else "",
                            actor=invited_by.get_full_name() or invited_by.username)
    return service.send(user, "verify_email", url=url)


def send_reset_email(user):
    url = f"{settings.FRONTEND_URL}/reset-password?uid={encode_uid(user)}&token={reset_token.make_token(user)}"
    return service.send(user, "reset_password", url=url)
