from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.text import slugify


class Organization(models.Model):
    """The tenant. Every record in the CRM belongs to exactly one organization."""

    PLAN_CHOICES = [("free", "Free"), ("pro", "Pro"), ("business", "Business")]

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default="free")
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "org"
            slug, n = base, 1
            while Organization.objects.filter(slug=slug).exists():
                n += 1
                slug = f"{base}-{n}"
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class User(AbstractUser):
    ROLE_CHOICES = [("admin", "Admin"), ("manager", "Manager"), ("agent", "Agent")]

    email = models.EmailField(unique=True)
    LANG_CHOICES = [("ar", "العربية"), ("en", "English")]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="agent")
    email_verified = models.BooleanField(default=False)
    language = models.CharField(max_length=2, choices=LANG_CHOICES, default="ar")
    email_notifications = models.BooleanField(default=True)
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="members", null=True, blank=True
    )

    @property
    def is_org_admin(self):
        return self.role == "admin"

    @property
    def sees_all(self):
        """Admins and managers see the whole organization; agents only their own records."""
        return self.role in ("admin", "manager")

    def __str__(self):
        return self.username
