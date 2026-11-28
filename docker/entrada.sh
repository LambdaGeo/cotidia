#!/bin/sh
# Aplica as migrações a cada subida (é idempotente) e entrega o controle ao servidor.
set -e
python manage.py migrate --noinput
exec "$@"
