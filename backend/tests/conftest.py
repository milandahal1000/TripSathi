"""Test environment defaults; endpoint tests replace database connections."""

import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/tripsathi_test"
)
