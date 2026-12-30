"""Serve the compiled planner and API together on the Railway service port."""

from pathlib import Path

from frontend import FrontendFiles
from main import app

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"

# Register this last, after FastAPI's API routes.
app.mount("/", FrontendFiles(DIST), name="frontend")
