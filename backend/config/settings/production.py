"""Ajustes de producción (Dokploy). Requiere DJANGO_SECRET_KEY real y HTTPS delante."""

from .base import *  # noqa: F401,F403
from .base import env_bool

DEBUG = False
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", False)

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(env("DJANGO_HSTS_SECONDS", "3600"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = False

if SECRET_KEY == "dev-only-insecure-key-change-me":  # noqa: F405
    raise RuntimeError("Defina DJANGO_SECRET_KEY en producción.")

# En producción la cola de tareas va siempre por Redis (no por disco).
if not REDIS_URL:  # noqa: F405
    raise RuntimeError("Defina REDIS_URL en producción.")
