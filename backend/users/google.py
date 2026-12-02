from django.conf import settings


def verify_google_credential(credential):
    """Verify a Google Identity Services ID token (signature, audience, expiry). Returns its claims."""
    from google.auth.transport import requests as g_requests
    from google.oauth2 import id_token

    info = id_token.verify_oauth2_token(credential, g_requests.Request(), settings.GOOGLE_CLIENT_ID)
    if info.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise ValueError("wrong issuer")
    if not info.get("email") or not info.get("email_verified"):
        raise ValueError("Google email is not verified")
    return info
