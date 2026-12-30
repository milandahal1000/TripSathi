"""Serve the React entry point for page requests and preserve HTTP error codes."""

from pathlib import Path

from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.types import Scope

PAGES = {"/about", "/contact", "/admin", "/status"}


class FrontendFiles(StaticFiles):
    def __init__(self, directory: Path):
        super().__init__(directory=directory, html=True)
        self.index = directory / "index.html"

    async def get_response(self, path: str, scope: Scope) -> Response:
        if (
            scope["method"] in {"GET", "HEAD"}
            and scope["path"].removesuffix("/") in PAGES
        ):
            return FileResponse(self.index)
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            # Missing API routes and assets must never receive the React shell.
            if (
                exc.status_code != 404
                or path.split("/", 1)[0] in {"api", "assets", "photos"}
                or Path(path).suffix not in {"", ".html"}
            ):
                raise
            return FileResponse(
                self.index, status_code=404, headers={"X-Robots-Tag": "noindex"}
            )
