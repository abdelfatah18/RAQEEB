"""Email templates (Arabic + English). Each kind -> {lang: (subject, body)}."""
import re

from django.conf import settings
from django.utils.html import escape

# Account/security emails: always sent, even if the user turned notifications off.
TRANSACTIONAL = {"verify_email", "invited", "reset_password"}

PLAN_NAMES = {
    "ar": {"free": "المجانية", "pro": "الاحترافية", "business": "الأعمال"},
    "en": {"free": "Free", "pro": "Pro", "business": "Business"},
}

T = {
    "verify_email": {
        "ar": ("فعّل حسابك في AI CRM",
               "مرحبًا {name}،\n\nشكرًا لتسجيلك. اضغط على الرابط التالي لتأكيد بريدك الإلكتروني وتفعيل حسابك:\n{url}\n\n"
               "الرابط صالح لمدة 48 ساعة. لو لم تقم بإنشاء هذا الحساب فتجاهل هذه الرسالة."),
        "en": ("Activate your AI CRM account",
               "Hi {name},\n\nThanks for signing up. Open this link to confirm your email and activate your account:\n{url}\n\n"
               "The link is valid for 48 hours. If you did not create this account, ignore this email."),
    },
    "invited": {
        "ar": ("تمت دعوتك للانضمام إلى {org}",
               "مرحبًا {name}،\n\nقام {actor} بإضافتك إلى فريق {org} على AI CRM. اضغط على الرابط لتأكيد بريدك وتفعيل حسابك:\n{url}\n\n"
               "الرابط صالح لمدة 48 ساعة."),
        "en": ("You were invited to join {org}",
               "Hi {name},\n\n{actor} added you to the {org} team on AI CRM. Open this link to confirm your email and activate your account:\n{url}\n\n"
               "The link is valid for 48 hours."),
    },
    "reset_password": {
        "ar": ("إعادة تعيين كلمة المرور",
               "مرحبًا {name}،\n\nوصلنا طلب لإعادة تعيين كلمة مرور حسابك. اضغط على الرابط لاختيار كلمة مرور جديدة:\n{url}\n\n"
               "الرابط صالح لمدة 48 ساعة. لو لم تطلب ذلك فتجاهل الرسالة وستبقى كلمة مرورك كما هي."),
        "en": ("Reset your password",
               "Hi {name},\n\nWe received a request to reset your password. Open this link to choose a new one:\n{url}\n\n"
               "The link is valid for 48 hours. If you did not ask for this, ignore this email and your password stays the same."),
    },
    "lead_assigned": {
        "ar": ("تم إسناد عميل محتمل لك: {title}",
               "مرحبًا {name}،\n\nقام {actor} بإسناد العميل المحتمل «{title}» إليك.\nتواصل معه بأسرع وقت، فسرعة الرد هي أكبر عامل في إتمام البيع.\n{url}"),
        "en": ("A lead was assigned to you: {title}",
               "Hi {name},\n\n{actor} assigned the lead \"{title}\" to you.\nReach out as soon as you can - response speed is the biggest factor in closing.\n{url}"),
    },
    "deal_assigned": {
        "ar": ("تم إسناد صفقة لك: {title}", "مرحبًا {name}،\n\nقام {actor} بإسناد الصفقة «{title}» إليك.\n{url}"),
        "en": ("A deal was assigned to you: {title}", "Hi {name},\n\n{actor} assigned the deal \"{title}\" to you.\n{url}"),
    },
    "task_assigned": {
        "ar": ("مهمة جديدة لك: {title}", "مرحبًا {name}،\n\nقام {actor} بإسناد المهمة «{title}» إليك.\n{url}"),
        "en": ("New task for you: {title}", "Hi {name},\n\n{actor} assigned the task \"{title}\" to you.\n{url}"),
    },
    "deal_won": {
        "ar": ("تم الفوز بصفقة: {title}", "مرحبًا {name}،\n\nتم إغلاق الصفقة «{title}» بنجاح بقيمة {value} (بواسطة {actor}).\n{url}"),
        "en": ("Deal won: {title}", "Hi {name},\n\nThe deal \"{title}\" was closed as won, worth {value} (by {actor}).\n{url}"),
    },
    "deal_lost": {
        "ar": ("تم تسجيل خسارة صفقة: {title}", "مرحبًا {name}،\n\nقام {actor} بتسجيل الصفقة «{title}» كخسارة.\n{url}"),
        "en": ("Deal lost: {title}", "Hi {name},\n\n{actor} marked the deal \"{title}\" as lost.\n{url}"),
    },
    "payment_success": {
        "ar": ("تم تفعيل خطة {plan}", "مرحبًا {name}،\n\nاستلمنا دفعتك وتم تفعيل خطة {plan} حتى {until}.\n{url}"),
        "en": ("Your {plan} plan is active", "Hi {name},\n\nWe received your payment and your {plan} plan is active until {until}.\n{url}"),
    },
    "payment_failed": {
        "ar": ("لم تكتمل عملية الدفع", "مرحبًا {name}،\n\nلم تكتمل عملية الدفع لخطة {plan}. لم يتم خصم أي مبلغ منك. يمكنك المحاولة مرة أخرى:\n{url}"),
        "en": ("Your payment did not go through", "Hi {name},\n\nThe payment for the {plan} plan did not complete. You can try again:\n{url}"),
    },
    "plan_expiring": {
        "ar": ("اشتراكك ينتهي خلال {days} يوم", "مرحبًا {name}،\n\nينتهي اشتراك خطة {plan} خلال {days} يوم. جدّد الآن حتى لا تتوقف الإضافة لدى فريقك:\n{url}"),
        "en": ("Your subscription ends in {days} day(s)", "Hi {name},\n\nYour {plan} plan ends in {days} day(s). Renew now so your team can keep adding records:\n{url}"),
    },
    "task_digest": {
        "ar": ("ملخص مهامك اليوم", "مرحبًا {name}،\n\nلديك {overdue} مهمة متأخرة و{today} مهمة مستحقة اليوم.\n{url}"),
        "en": ("Your tasks for today", "Hi {name},\n\nYou have {overdue} overdue task(s) and {today} due today.\n{url}"),
    },
}

FOOTER = {
    "ar": "\n\n—\nتصلك هذه الرسالة لأنك عضو في فريق على AI CRM. يمكنك إيقاف إشعارات البريد من صفحة الإعدادات.",
    "en": "\n\n—\nYou get this because you are a member of a team on AI CRM. You can turn email notifications off in Settings.",
}

_URL = re.compile(r"https?://[^\s<]+")


def one_line(value):
    """Collapse whitespace/newlines (user-controlled names must never break email headers)."""
    return " ".join(str(value).split())


def to_html(text, lang):
    body = escape(text)
    body = _URL.sub(lambda m: f'<a href="{m.group(0)}">{m.group(0)}</a>', body).replace("\n", "<br>")
    direction = "rtl" if lang == "ar" else "ltr"
    return (f'<div dir="{direction}" style="font-family:Tahoma,Arial,sans-serif;font-size:15px;'
            f'line-height:1.8;color:#1e2330">{body}</div>')


def render(kind, lang, user, **ctx):
    lang = lang if lang in ("ar", "en") else "ar"
    subject_t, body_t = T[kind][lang]
    values = {k: one_line(v) for k, v in ctx.items()}
    if "plan" in values:
        values["plan"] = PLAN_NAMES[lang].get(values["plan"], values["plan"])
    values.setdefault("name", one_line(user.first_name or user.username))
    values.setdefault("url", settings.FRONTEND_URL)
    subject = one_line(subject_t.format_map(_Safe(values)))
    body = body_t.format_map(_Safe(values))
    if kind not in TRANSACTIONAL:
        body += FOOTER[lang]
    return subject, body, to_html(body, lang)


class _Safe(dict):
    def __missing__(self, key):
        return ""
