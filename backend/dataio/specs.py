"""What can be imported/exported per resource, with English + Arabic header aliases."""
from .readers import norm_header

AR_STATUS = {"جديد": "new", "تم التواصل": "contacted", "مؤهل": "qualified", "مؤهّل": "qualified", "خسارة": "lost"}
AR_SOURCE = {"الموقع": "website", "ترشيح": "referral", "سوشيال ميديا": "social", "إعلانات": "ads", "تواصل مباشر": "cold", "أخرى": "other"}
AR_STAGE = {"استكشاف": "prospecting", "تأهيل": "qualification", "عرض سعر": "proposal", "تفاوض": "negotiation", "تم الفوز": "won", "خسارة": "lost"}


def F(name, aliases, kind="str", choices=None, ar=None, required=False):
    return {"name": name, "aliases": aliases, "kind": kind, "choices": choices, "ar": ar or {}, "required": required}


def _specs():
    from crm.models import Company, Contact, Deal
    from leads.models import Lead

    return {
        "leads": {
            "model": Lead,
            "limit_key": "leads",
            "dedupe": "email",
            "fields": [
                F("name", ["name", "full name", "الاسم", "اسم العميل"], required=True),
                F("email", ["email", "e-mail", "البريد", "البريد الإلكتروني", "الايميل", "الإيميل"]),
                F("phone", ["phone", "mobile", "tel", "الهاتف", "الموبايل", "رقم الهاتف", "التليفون", "الجوال"]),
                F("company_name", ["company", "company name", "الشركة", "اسم الشركة"]),
                F("status", ["status", "الحالة"], "choice", [k for k, _ in Lead.STATUS_CHOICES], AR_STATUS),
                F("source", ["source", "المصدر"], "choice", [k for k, _ in Lead.SOURCE_CHOICES], AR_SOURCE),
                F("estimated_value", ["estimated value", "value", "القيمة", "القيمة المتوقعة"], "decimal"),
                F("notes", ["notes", "ملاحظات"]),
            ],
        },
        "contacts": {
            "model": Contact,
            "limit_key": "contacts",
            "dedupe": "email",
            "fields": [
                F("first_name", ["first name", "name", "الاسم الأول", "الاسم"], required=True),
                F("last_name", ["last name", "اسم العائلة"]),
                F("email", ["email", "e-mail", "البريد", "البريد الإلكتروني", "الايميل", "الإيميل"]),
                F("phone", ["phone", "mobile", "tel", "الهاتف", "الموبايل", "رقم الهاتف", "التليفون", "الجوال"]),
                F("job_title", ["job title", "title", "المسمى الوظيفي", "الوظيفة"]),
                F("company", ["company", "company name", "الشركة", "اسم الشركة"], "relation"),
            ],
        },
        "companies": {
            "model": Company,
            "limit_key": None,
            "dedupe": "name",
            "fields": [
                F("name", ["name", "company", "company name", "الاسم", "اسم الشركة", "الشركة"], required=True),
                F("industry", ["industry", "المجال"]),
                F("phone", ["phone", "tel", "الهاتف", "التليفون"]),
                F("website", ["website", "url", "الموقع"]),
                F("address", ["address", "العنوان"]),
            ],
        },
        "deals": {
            "model": Deal,
            "limit_key": "deals",
            "dedupe": None,
            "fields": [
                F("title", ["title", "deal", "name", "العنوان", "الصفقة", "الاسم"], required=True),
                F("value", ["value", "amount", "القيمة", "المبلغ"], "decimal"),
                F("currency", ["currency", "العملة"]),
                F("stage", ["stage", "المرحلة"], "choice", [k for k, _ in Deal.STAGE_CHOICES], AR_STAGE),
                F("expected_close_date", ["expected close date", "close date", "تاريخ الإغلاق المتوقع", "تاريخ الإغلاق"], "date"),
                F("company", ["company", "company name", "الشركة", "اسم الشركة"], "relation"),
                F("contact_email", ["contact email", "contact", "بريد جهة الاتصال", "جهة الاتصال"], "relation"),
            ],
        },
    }


def get_spec(resource):
    return _specs().get(resource)


def alias_map(spec):
    """normalised header -> field spec (first field wins when two share an alias)."""
    m = {}
    for f in spec["fields"]:
        for a in [f["name"], *f["aliases"]]:
            m.setdefault(norm_header(a), f)
    return m


def template_headers(spec):
    return [f["name"] for f in spec["fields"]]
