from django.utils import timezone
from rest_framework.exceptions import APIException

from .plans import PLANS


class PlanLimitExceeded(APIException):
    status_code = 402
    default_code = "plan_limit"


def effective_plan(org):
    """The plan the organization is really entitled to right now."""
    if org.plan == "free":
        return "free"
    sub = getattr(org, "subscription", None)
    if sub is None:
        return org.plan  # granted manually from the admin panel
    if sub.current_period_end is None or sub.current_period_end < timezone.now():
        return "free"  # paid period is over: data stays, new records are limited
    return org.plan


def count_usage(org, key):
    from crm.models import Contact, Deal
    from leads.models import Lead

    if key == "ai_requests":
        from ai.quota import used_this_month

        return used_this_month(org)
    if key == "users":
        return org.members.filter(is_active=True).count()
    model = {"leads": Lead, "contacts": Contact, "deals": Deal}[key]
    return model.objects.filter(organization=org).count()


def usage(org):
    return {k: count_usage(org, k) for k in ("users", "leads", "contacts", "deals", "ai_requests")}


def enforce_limit(org, key, adding=1):
    plan = effective_plan(org)
    limit = PLANS[plan]["limits"][key]
    if limit is None:
        return
    if count_usage(org, key) + adding > limit:
        raise PlanLimitExceeded(
            detail={
                "detail": (
                    f"You reached the {key} limit of your {plan} plan ({limit}). Upgrade to add more. "
                    f"وصلت للحد الأقصى في خطتك الحالية ({key}: {limit}). قم بترقية الخطة للمتابعة."
                ),
                "code": "plan_limit",
                "limit_key": key,
            }
        )
