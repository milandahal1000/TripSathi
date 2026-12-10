"""Load the offline artifact and refresh it after catalog changes in the MVP worker."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from app.db.session import SessionLocal
from app.services.recommendations.index import (
    DEFAULT_INDEX,
    DestinationIndex,
    active_documents,
    fingerprint,
)

logger = logging.getLogger(__name__)


def refresh_index(path: Path, current: DestinationIndex | None) -> DestinationIndex:
    with SessionLocal() as db:
        documents = active_documents(db)
    if current is not None and current.catalog_fingerprint == fingerprint(documents):
        return current
    index = DestinationIndex.build(documents)
    index.publish(path)
    return index


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        app.state.recommendation_index = DestinationIndex.load(DEFAULT_INDEX)
    except (OSError, ValueError):
        app.state.recommendation_index = None
        logger.warning("Recommendation index unavailable at startup")

    stop = asyncio.Event()

    async def refresh_loop() -> None:
        while not stop.is_set():
            try:
                app.state.recommendation_index = await asyncio.to_thread(
                    refresh_index, DEFAULT_INDEX, app.state.recommendation_index
                )
            except Exception:
                logger.exception("Recommendation index refresh failed")
            try:
                await asyncio.wait_for(stop.wait(), timeout=5)
            except TimeoutError:
                pass

    worker = asyncio.create_task(refresh_loop())
    try:
        yield
    finally:
        stop.set()
        await worker
