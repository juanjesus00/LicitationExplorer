#!/bin/sh
set -e

# Aplica migraciones antes de arrancar. Las semillas demo NUNCA se cargan aquí.
if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  python manage.py migrate --noinput
fi

exec "$@"
