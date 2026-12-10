#!/bin/sh
set -e

DB_PATH="${DJANGO_DB_PATH:-/app/data/db.sqlite3}"
mkdir -p "$(dirname "$DB_PATH")" /app/media /app/staticfiles

python3 manage.py migrate --noinput
python3 manage.py collectstatic --noinput

exec "$@"
