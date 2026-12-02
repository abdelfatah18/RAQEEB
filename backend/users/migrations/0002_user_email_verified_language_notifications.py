from django.db import migrations, models


def verify_existing_users(apps, schema_editor):
    """Accounts created before email verification existed keep working."""
    User = apps.get_model("users", "User")
    User.objects.update(email_verified=True)


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="email_verified",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="user",
            name="language",
            field=models.CharField(choices=[("ar", "العربية"), ("en", "English")], default="ar", max_length=2),
        ),
        migrations.AddField(
            model_name="user",
            name="email_notifications",
            field=models.BooleanField(default=True),
        ),
        migrations.RunPython(verify_existing_users, migrations.RunPython.noop),
    ]
