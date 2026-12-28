from .base import *  # noqa: F401,F403
from .base import build_databases, env_bool

DEBUG = env_bool("DJANGO_DEBUG", True)
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", True)

# Dev usa SQLite por defecto. Ponga USE_SQLITE=false para usar PostgreSQL de Docker.
DATABASES = build_databases(sqlite_default=True)
