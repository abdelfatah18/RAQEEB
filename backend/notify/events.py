"""Who gets told about what. Rule of thumb: the person who must act (assignee/owner) or who is
accountable (org admins for wins and billing). Never the person who did the action themselves."""
from django.conf import settings

from . import service


def _url(path):
    return f"{settings.FRONTEND_URL}{path}"


def _actor_name(actor):
    return actor.get_full_name() or actor.username


def org_admins(org, exclude_id=None):
    qs = org.members.filter(is_active=True, role="admin")
    return qs.exclude(pk=exclude_id) if exclude_id else qs


def _title(obj):
    return getattr(obj, "name", None) or getattr(obj, "title", None) or str(obj)


PATHS = {"lead": "/leads", "deal": "/pipeline", "task": "/tasks"}


def assigned(obj, kind, actor):
    """A record was created for / reassigned to someone else -> tell that person."""
    owner = getattr(obj, "owner", None)
    if owner is None or owner.pk == actor.pk or owner.organization_id != obj.organization_id:
        return
    service.send(owner, f"{kind}_assigned", title=_title(obj), actor=_actor_name(actor), url=_url(PATHS[kind]))


def deal_stage_changed(deal, actor):
    ctx = dict(title=deal.title, actor=_actor_name(actor), url=_url("/pipeline"),
               value=f"{deal.value} {deal.currency}")
    owner = deal.owner
    if deal.stage == "won":
        told = set()
        if owner and owner.pk != actor.pk:
            service.send(owner, "deal_won", **ctx)
            told.add(owner.pk)
        for admin in org_admins(deal.organization, exclude_id=actor.pk):
            if admin.pk not in told:
                service.send(admin, "deal_won", **ctx)
    elif deal.stage == "lost" and owner and owner.pk != actor.pk:
        service.send(owner, "deal_lost", **ctx)


def payment_success(payment):
    sub = getattr(payment.organization, "subscription", None)
    until = sub.current_period_end.strftime("%Y-%m-%d") if sub and sub.current_period_end else ""
    for admin in org_admins(payment.organization):
        service.send(admin, "payment_success", plan=payment.plan, until=until, url=_url("/billing"))


def payment_failed(payment):
    for admin in org_admins(payment.organization):
        service.send(admin, "payment_failed", plan=payment.plan, url=_url("/billing"))
