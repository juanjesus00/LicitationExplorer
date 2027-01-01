#!/bin/sh
# Arranca Celery en local: un worker y el planificador (beat) en el mismo proceso.
# Debe quedarse en marcha: ejecuta cada día la importación de PLACSP.
# Linux / macOS:  ./scripts/celery-local.sh
set -e
cd "$(dirname "$0")/.."
if [ -x .venv/bin/python ]; then
  CELERY=".venv/bin/celery"
else
  CELERY="celery"
fi
exec "$CELERY" -A config worker --beat -E -l INFO -n worker.celery@%h --schedule var/celery/celerybeat-schedule "$@"
