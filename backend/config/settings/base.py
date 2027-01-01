"""Configuración base. Todos los secretos y ajustes se leen de variables de entorno."""

import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parents[2]


def _load_dotenv(path):
    """Carga pares CLAVE=valor de un .env local. No sobrescribe variables ya definidas."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv(BASE_DIR / ".env")
env = os.environ.get


def env_bool(name, default=False):
    return env(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def env_list(name, default=""):
    return [v.strip() for v in env(name, default).split(",") if v.strip()]


APP_NAME = env("APP_NAME", "LicitaRadar")
SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    "apps.accounts",
    "apps.companies",
    "apps.territories",
    "apps.tenders",
    "apps.matching",
    "apps.alerts",
    "apps.analysis",
    "apps.technical_memories",
    "apps.ingestion",
    "apps.billing",
    "apps.audit",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

def build_databases(sqlite_default=False):
    """Elige la base de datos.

    Orden: DATABASE_URL (si existe), luego USE_SQLITE, luego PostgreSQL.
    USE_SQLITE usa db.sqlite3 en backend/. Su valor por defecto depende del modo:
    development usa SQLite, production usa PostgreSQL (Docker).
    """
    url = env("DATABASE_URL")
    if url:
        return {"default": dj_database_url.parse(url, conn_max_age=60)}
    if env_bool("USE_SQLITE", sqlite_default):
        return {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
    return {
        "default": dj_database_url.parse("postgres://licita:licita@localhost:5432/licitaradar", conn_max_age=60)
    }


DATABASES = build_databases()

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-es"
TIME_ZONE = "Europe/Madrid"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", str(BASE_DIR / "media")))
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Almacenamiento de documentos: local por defecto. En producción, montar un volumen persistente
# en MEDIA_ROOT. Para S3 compatible, ver README (pendiente de integrar).
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MAX_UPLOAD_MB = int(env("MAX_UPLOAD_MB", "20"))

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework_simplejwt.authentication.JWTAuthentication",),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "config.pagination.StandardPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": ("django_filters.rest_framework.DjangoFilterBackend",),
    "EXCEPTION_HANDLER": "config.exceptions.custom_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": ("rest_framework.throttling.ScopedRateThrottle",),
    "DEFAULT_THROTTLE_RATES": {
        "login": env("RATE_LOGIN", "10/min"),
        "register": env("RATE_REGISTER", "5/min"),
        "ai": env("RATE_AI", "30/min"),
        "upload": env("RATE_UPLOAD", "30/min"),
        "public": env("RATE_PUBLIC", "120/min"),
        "guest": env("RATE_GUEST", "20/hour"),
    },
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
}

if DEBUG:
    REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = (
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    )

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(env("JWT_ACCESS_MINUTES", "15"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(env("JWT_REFRESH_DAYS", "7"))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": f"{APP_NAME} API",
    "DESCRIPTION": "API v1 de la plataforma de búsqueda de licitaciones.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
FRONTEND_URL = env("FRONTEND_URL", "http://localhost:5173")

EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "localhost")
EMAIL_PORT = int(env("EMAIL_PORT", "1025"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", False)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "LicitaRadar <no-reply@licitaradar.local>")

# Proveedor de IA: "mock" (sin claves) o el que se configure más adelante.
AI_PROVIDER = env("AI_PROVIDER", "mock")
AI_API_KEY = env("AI_API_KEY", "")
AI_MODEL = env("AI_MODEL", "")
AI_BASE_URL = env("AI_BASE_URL", "")
EMBEDDING_MODEL = env("EMBEDDING_MODEL", "")

# Celery. Con REDIS_URL usa Redis como cola (producción). Sin REDIS_URL usa una cola
# en disco (backend/var/celery), para que el worker y beat funcionen en local sin Docker.
REDIS_URL = env("REDIS_URL", "")
CELERY_LOCAL_DIR = Path(env("CELERY_LOCAL_DIR", str(BASE_DIR / "var" / "celery")))
if REDIS_URL:
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL
else:
    (CELERY_LOCAL_DIR / "results").mkdir(parents=True, exist_ok=True)
    (CELERY_LOCAL_DIR / "processed").mkdir(parents=True, exist_ok=True)
    CELERY_BROKER_URL = "filesystem://"
    CELERY_BROKER_TRANSPORT_OPTIONS = {
        "data_folder_in": str(CELERY_LOCAL_DIR),
        "data_folder_out": str(CELERY_LOCAL_DIR),
        "data_folder_processed": str(CELERY_LOCAL_DIR / "processed"),
        "stored_in": "file",
    }
    CELERY_RESULT_BACKEND = CELERY_LOCAL_DIR.as_uri() + "/results"
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", False)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE_FILENAME = str(CELERY_LOCAL_DIR / "celerybeat-schedule")
# Importación diaria del feed PLACSP (requiere los procesos "celery worker" y "celery beat").
# PLACSP_DAILY_PAGES: páginas del feed que se revisan cada día (las más recientes).
PLACSP_DAILY_PAGES = int(env("PLACSP_DAILY_PAGES", "3"))
CELERY_BEAT_SCHEDULE = {
    "import-placsp-daily": {
        "task": "ingestion.import_placsp",
        "schedule": crontab(
            minute=int(env("PLACSP_DAILY_MINUTE", "0")),
            hour=int(env("PLACSP_DAILY_HOUR", "6")),
        ),
    },
}

# Cabeceras de seguridad (se refuerzan en producción).
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True

# Seeds demo: nunca se cargan automáticamente fuera de desarrollo.
DEMO_PASSWORD = env("DEMO_PASSWORD", "DemoLicita2026!")

# Stripe: preparado, no activo en el MVP.
STRIPE_SECRET_KEY = env("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = env("STRIPE_WEBHOOK_SECRET", "")

# Analítica: preparada (PostHog/Plausible). Desactivada si no hay clave.
ANALYTICS_PROVIDER = env("ANALYTICS_PROVIDER", "")
ANALYTICS_KEY = env("ANALYTICS_KEY", "")
