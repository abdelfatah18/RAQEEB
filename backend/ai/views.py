import logging

from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from billing.limits import enforce_limit
from crm.models import Contact, Deal
from leads.models import Lead
from . import client
from .context import build_prompt, recent_notes, system_prompt
from .quota import record_use
from .scoring import rules_score

log = logging.getLogger(__name__)

MODELS = {"lead": Lead, "contact": Contact, "deal": Deal}


def get_record(request, kind, pk):
    """Fetch a record the caller is allowed to see (same org; agents only their own)."""
    model = MODELS.get(kind)
    if model is None:
        raise ValidationError({"kind": "must be lead, contact or deal"})
    user = request.user
    qs = model.objects.filter(organization=user.organization)
    if not user.sees_all:
        qs = qs.filter(owner=user)
    try:
        return qs.get(pk=pk)
    except (model.DoesNotExist, ValueError, TypeError):
        raise NotFound()


def lang_of(request):
    return "en" if request.data.get("lang") == "en" else "ar"


def run_ai(request, system, prompt, max_tokens=700):
    """Quota check -> model call -> count the use. Raises 402 over quota, 503 if AI is down."""
    if not client.is_configured():
        return None
    enforce_limit(request.user.organization, "ai_requests")
    try:
        text = client.complete(system, prompt, max_tokens)
    except client.AIUnavailable as e:
        log.warning("AI call failed: %s", e)
        return None
    record_use(request.user.organization)
    return text


def unavailable():
    return Response(
        {"detail": "AI is not available right now. Check ANTHROPIC_API_KEY on the server.", "code": "ai_unavailable"},
        status=503,
    )


class StatusView(APIView):
    def get(self, request):
        return Response({"configured": client.is_configured()})


class ScoreLeadView(APIView):
    def post(self, request):
        lead = get_record(request, "lead", request.data.get("lead"))
        lang = lang_of(request)
        notes_count = len(recent_notes("lead", lead))
        task = (
            'Rate how likely this lead is to become a paying customer. Reply with ONLY JSON: '
            '{"score": <integer 0-100>, "reason": "<one or two short sentences>"}'
        )
        source, score, reason = "rules", None, None
        text = run_ai(request, system_prompt(lang), build_prompt("lead", lead, task), 300)
        if text:
            try:
                data = client.parse_json(text)
                score = max(0, min(100, int(data["score"])))
                reason = str(data.get("reason", ""))[:500]
                source = "ai"
            except (ValueError, KeyError, TypeError):
                log.warning("Could not parse AI score reply")
        if score is None:
            score, reason = rules_score(lead, notes_count)
        lead.ai_score, lead.ai_score_reason, lead.ai_scored_at = score, reason, timezone.now()
        lead.save(update_fields=["ai_score", "ai_score_reason", "ai_scored_at"])
        return Response({"score": score, "reason": reason, "source": source})


class SummarizeView(APIView):
    def post(self, request):
        kind = request.data.get("kind")
        obj = get_record(request, kind, request.data.get("id"))
        task = (
            "Summarize this customer's situation and the history of interactions in 3-5 short bullet "
            "points, then add one line starting with the next recommended action."
        )
        text = run_ai(request, system_prompt(lang_of(request)), build_prompt(kind, obj, task), 500)
        return Response({"summary": text}) if text else unavailable()


class NextStepView(APIView):
    def post(self, request):
        deal = get_record(request, "deal", request.data.get("deal"))
        task = (
            "Suggest the single best next step to move this deal forward. Reply with ONLY JSON: "
            '{"suggestion": "<one or two sentences>", "task_title": "<short task title>", '
            '"due_in_days": <integer 0-14>}'
        )
        text = run_ai(request, system_prompt(lang_of(request)), build_prompt("deal", deal, task), 300)
        if not text:
            return unavailable()
        try:
            d = client.parse_json(text)
            return Response({
                "suggestion": str(d["suggestion"])[:600],
                "task_title": str(d.get("task_title", ""))[:200],
                "due_in_days": max(0, min(14, int(d.get("due_in_days", 2)))),
            })
        except (ValueError, KeyError, TypeError):
            return Response({"suggestion": text[:600], "task_title": "", "due_in_days": 2})


class DraftView(APIView):
    def post(self, request):
        kind = request.data.get("kind")
        obj = get_record(request, kind, request.data.get("id"))
        channel = "whatsapp" if request.data.get("channel") == "whatsapp" else "email"
        goal = str(request.data.get("goal", "")).strip()[:300] or "follow up politely"
        task = (
            f"Write a short {channel} message to this customer. Goal: {goal}. "
            + ("Keep it to 2-3 sentences, friendly, no subject line. " if channel == "whatsapp"
               else "Include a subject line on the first line, then the body. ")
            + "Return only the message text, ready to send, with no commentary."
        )
        text = run_ai(request, system_prompt(lang_of(request)), build_prompt(kind, obj, task), 500)
        return Response({"text": text}) if text else unavailable()
