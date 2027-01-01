from .base import *  # noqa: F401,F403
from .base import build_databases, env_bool

DEBUG = env_bool("DJANGO_DEBUG", True)
# Local: las tareas se encolan y las ejecuta "celery worker" (use CELERY_TASK_ALWAYS_EAGER=true
# para ejecutarlas en el mismo proceso, sin worker).
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", False)

# Dev usa SQLite por defecto. Ponga USE_SQLITE=false para usar PostgreSQL de Docker.
DATABASES = build_databases(sqlite_default=True)
