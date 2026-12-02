
from django.apps import apps

model_names = [
    ("users", "Organization"),
    ("users", "User"),
    ("leads", "Lead"),
    ("crm", "Company"),
    ("crm", "Contact"),
    ("crm", "Deal"),
    ("crm", "Task"),
    ("crm", "Note"),
]

for app_name, model_name in model_names:
    Model = apps.get_model(app_name, model_name)

    print(f"\n========== {app_name}.{model_name} ==========")

    for field in Model._meta.fields:
        related = None

        if field.is_relation and field.related_model:
            related = field.related_model.__name__

        print(
            f"{field.name}: "
            f"type={field.get_internal_type()}, "
            f"null={field.null}, "
            f"blank={field.blank}, "
            f"default={field.default}, "
            f"unique={field.unique}, "
            f"related={related}"
        )

    print("Unique together:", Model._meta.unique_together)
    print("Constraints:", Model._meta.constraints)
