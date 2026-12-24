"""Validate the HTTPS deployment profile before serving requests."""

from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured


def validate_https(*, secret, hosts, password, webhook, demo_code):
    if demo_code:
        raise ImproperlyConfigured("DEMO_OTP is restricted to local development.")
    if (
        len(secret) < 50
        or len(set(secret)) < 5
        or secret.startswith("django-insecure-")
    ):
        raise ImproperlyConfigured("Generate a separate random SECRET_KEY.")
    if not password or password == "tempo-local":
        raise ImproperlyConfigured("Set a non-demo database password.")
    if not hosts or any(
        host in ("localhost", "127.0.0.1", "") or "*" in host for host in hosts
    ):
        raise ImproperlyConfigured("Set explicit ALLOWED_HOSTS.")
    url = urlsplit(webhook)
    if url.scheme != "https" or not url.hostname or url.username is not None:
        raise ImproperlyConfigured("Use an HTTPS webhook URL without credentials.")
