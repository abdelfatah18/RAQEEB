"""Validate rows and (optionally) create records. All records are forced into the caller's organization."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from billing.limits import count_usage, effective_plan
from billing.plans import PLANS
from . import readers
from .specs import alias_map

MAX_ERRORS_SHOWN = 50
FK_EXCLUDE = ["organization", "owner", "company", "contact", "created_by"]


def remaining_capacity(org, limit_key):
    if not limit_key:
        return None
    limit = PLANS[effective_plan(org)]["limits"][limit_key]
    if limit is None:
        return None
    return max(0, limit - count_usage(org, limit_key))


def _clean_value(f, raw):
    if f["kind"] == "date":
        return readers.parse_date(raw)
    text = readers.cell_text(raw)
    if text == "":
        return None
    if f["kind"] == "decimal":
        return readers.parse_decimal(text)
    if f["kind"] == "choice":
        low = text.lower()
        if low in f["choices"]:
            return low
        if text in f["ar"]:
            return f["ar"][text]
        raise ValueError(f"invalid {f['name']} '{text}' (allowed: {', '.join(f['choices'])})")
    return text


def _validation_message(e):
    if hasattr(e, "message_dict"):
        return "; ".join(f"{k}: {' '.join(v)}" for k, v in e.message_dict.items())
    return "; ".join(e.messages)


def run_import(resource, spec, headers, rows, org, user, dry_run):
    model = spec["model"]
    amap = alias_map(spec)
    col_field = {i: amap[h] for i, h in enumerate(headers) if h in amap}
    mapped = {f["name"] for f in col_field.values()}
    missing = [f["name"] for f in spec["fields"] if f["required"] and f["name"] not in mapped]
    if missing:
        return {"fatal": f"Missing required column(s): {', '.join(missing)}"}

    dedupe = spec["dedupe"]
    seen = set()
    if dedupe:
        seen = {str(v).lower() for v in model.objects.filter(organization=org).exclude(**{dedupe: ""}).values_list(dedupe, flat=True)}

    capacity = remaining_capacity(org, spec["limit_key"])
    companies, contacts_by_email = {}, {}
    objs, errors, skipped, total = [], [], 0, 0
    stopped_at = None

    def company_for(name):
        if not name:
            return None
        key = name.lower()
        if key not in companies:
            from crm.models import Company

            found = Company.objects.filter(organization=org, name__iexact=name).first()
            if found is None and not dry_run:
                found = Company.objects.create(organization=org, owner=user, name=name)
            companies[key] = found
        return companies[key]

    def contact_for(email):
        if not email:
            return None
        key = email.lower()
        if key not in contacts_by_email:
            from crm.models import Contact

            contacts_by_email[key] = Contact.objects.filter(organization=org, email__iexact=email).first()
        return contacts_by_email[key]

    for idx, row in enumerate(rows, start=2):  # row 1 is the header
        cells = list(row) + [None] * (len(headers) - len(row))
        if not any(readers.cell_text(c) for c in cells):
            continue  # blank line
        total += 1
        if capacity is not None and len(objs) >= capacity:
            stopped_at = idx
            skipped += 1
            continue
        try:
            data, relation = {}, {}
            for i, f in col_field.items():
                value = _clean_value(f, cells[i] if i < len(cells) else None)
                if f["kind"] == "relation":
                    relation[f["name"]] = value
                elif value is not None:
                    data[f["name"]] = value
            if resource == "contacts" and data.get("first_name") and not data.get("last_name") and " " in data["first_name"]:
                data["first_name"], data["last_name"] = data["first_name"].split(" ", 1)
            if dedupe and data.get(dedupe):
                key = str(data[dedupe]).lower()
                if key in seen:
                    skipped += 1
                    continue
            extra = {"organization": org}
            if hasattr(model, "owner"):
                extra["owner"] = user
            if resource == "leads":
                extra["created_by"] = user
            obj = model(**extra, **data)
            obj.full_clean(exclude=FK_EXCLUDE)
            if relation.get("company"):
                obj.company = company_for(relation["company"])
            if relation.get("contact_email"):
                obj.contact = contact_for(relation["contact_email"])
            if resource == "deals" and obj.stage in ("won", "lost"):
                obj.closed_at = timezone.now()
        except ValidationError as e:
            errors.append({"row": idx, "error": _validation_message(e)})
            continue
        except ValueError as e:
            errors.append({"row": idx, "error": str(e)})
            continue
        if dedupe and data.get(dedupe):
            seen.add(str(data[dedupe]).lower())
        objs.append(obj)

    if stopped_at:
        errors.append({"row": stopped_at, "error": "Plan limit reached: the remaining rows were not imported. Upgrade to import more."})

    if not dry_run and objs:
        with transaction.atomic():
            model.objects.bulk_create(objs)

    return {
        "total": total,
        "created": len(objs),
        "skipped": skipped,
        "error_count": len(errors),
        "errors": errors[:MAX_ERRORS_SHOWN],
        "dry_run": dry_run,
    }
