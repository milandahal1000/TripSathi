#!/bin/sh
set -eu

/app/.venv/bin/alembic upgrade head
/app/.venv/bin/python -m app.services.destinations.import_csv
/app/.venv/bin/python -m app.services.destinations.import_planning

exec /app/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
