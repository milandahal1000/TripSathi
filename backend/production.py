"""Serve the compiled planner and API together on the Railway service port."""

from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from main import app

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


@app.api_route("/admin", methods=["GET", "HEAD"], include_in_schema=False)
@app.api_route("/admin/", methods=["GET", "HEAD"], include_in_schema=False)
@app.api_route("/status", methods=["GET", "HEAD"], include_in_schema=False)
def planner_page():
    return FileResponse(DIST / "index.html")


# Register this last, after FastAPI's API routes.
app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
