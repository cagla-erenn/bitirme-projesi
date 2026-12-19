#!/bin/sh
# Render başlangıcı: migration, isteğe bağlı yönetici/demo verisi, ardından gunicorn.
set -eu
python manage.py migrate --noinput
if [ -n "${ADMIN_USERNAME:-}" ] && [ -n "${ADMIN_PASSWORD:-}" ]; then
  printf '%s\n' "$ADMIN_PASSWORD" | python manage.py ensure_admin "$ADMIN_USERNAME"
fi
if [ "${SEED_DEMO:-0}" = "1" ] && [ -n "${DEMO_PASSWORD:-}" ]; then
  python manage.py seed_showcase
fi
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" \
  --workers "${WEB_CONCURRENCY:-2}" --threads 2 --timeout 60 --access-logfile -
