from django.conf import settings
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"


def issue_tokens(user):
    """Return a fresh access/refresh token pair for ``user``."""
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def attach_token_cookies(response, tokens):
    """Store the token pair in HttpOnly cookies so the browser session carries them."""
    common = {"path": "/", "httponly": True, "samesite": "Lax", "secure": not settings.DEBUG}
    response.set_cookie(
        ACCESS_COOKIE,
        tokens["access"],
        max_age=int(api_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
        **common,
    )
    response.set_cookie(
        REFRESH_COOKIE,
        tokens["refresh"],
        max_age=int(api_settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
        **common,
    )
    return response


def clear_token_cookies(response):
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/")
    return response
