import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

from . import emails

log = logging.getLogger(__name__)


def send(user, kind, **ctx):
    """Email ONE user. Never raises: a mail outage must not break the action that triggered it."""
    if not user.email or not user.is_active:
        return False
    if kind not in emails.TRANSACTIONAL:
        # product notifications only go to verified addresses of people who did not opt out
        if not user.email_verified or not user.email_notifications:
            return False
    try:
        subject, text, html = emails.render(kind, user.language, user, **ctx)
        msg = EmailMultiAlternatives(subject, text, settings.DEFAULT_FROM_EMAIL, [user.email])
        msg.attach_alternative(html, "text/html")
        msg.send()
        return True
    except Exception:  # noqa: BLE001
        log.exception("Could not send %s email to user %s", kind, user.pk)
        return False
