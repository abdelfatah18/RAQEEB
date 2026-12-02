from django.db.models import F
from django.utils import timezone

from .models import AIUsage


def month_start():
    return timezone.now().date().replace(day=1)


def record_use(org):
    row, _ = AIUsage.objects.get_or_create(organization=org, month=month_start())
    AIUsage.objects.filter(pk=row.pk).update(count=F("count") + 1)


def used_this_month(org):
    row = AIUsage.objects.filter(organization=org, month=month_start()).first()
    return row.count if row else 0
