"""Minimal Anthropic Messages API client (no SDK dependency)."""
import json
import re

from django.conf import settings


class AIUnavailable(Exception):
    """AI is not configured or the provider failed."""


def is_configured():
    return bool(settings.ANTHROPIC_API_KEY)


def complete(system, user, max_tokens=700):
    if not is_configured():
        raise AIUnavailable("AI is not configured on this server.")
    import requests

    try:
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": settings.ANTHROPIC_MODEL,
                "max_tokens": max_tokens,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
            timeout=45,
        )
    except requests.RequestException as e:
        raise AIUnavailable(f"Could not reach the AI provider: {e}") from e
    if r.status_code >= 400:
        raise AIUnavailable(f"AI provider error ({r.status_code}).")
    blocks = r.json().get("content", [])
    return "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()


def parse_json(text):
    """Pull the first JSON object out of a model reply (tolerates code fences / chatter)."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in reply")
    return json.loads(m.group(0))
