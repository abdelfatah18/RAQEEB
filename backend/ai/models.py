from django.db import models


class AIUsage(models.Model):
    """How many AI requests an organization used in a given month (counts against the plan)."""

    organization = models.ForeignKey("users.Organization", on_delete=models.CASCADE, related_name="+")
    month = models.DateField()  # first day of the month
    count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["organization", "month"], name="uniq_ai_usage_org_month")
        ]
