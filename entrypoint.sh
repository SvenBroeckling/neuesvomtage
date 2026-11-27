#!/bin/sh

/app/.venv/bin/python manage.py migrate
/app/.venv/bin/python manage.py collectstatic --noinput
/app/.venv/bin/python manage.py compress -f

# The news pages are cached, so two workers per replica are enough. WEB_WORKERS overrides it.
exec /app/.venv/bin/hypercorn -w "${WEB_WORKERS:-2}" -b 0.0.0.0:8080 neuesvomtage.asgi:application
