"""FastAPI application factory and ASGI entry point."""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.services.recommendations.runtime import lifespan

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create the application with versioned routes and configured CORS."""

    settings = get_settings()
    application = FastAPI(title="TripSathi API", version="0.1.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    application.include_router(api_router)

    @application.exception_handler(SQLAlchemyError)
    def database_error_handler(
        _request: Request, error: SQLAlchemyError
    ) -> JSONResponse:
        logger.error(
            "Database request failed",
            exc_info=(type(error), error, error.__traceback__),
        )
        return JSONResponse(
            status_code=503,
            content={"detail": "Database unavailable."},
        )

    return application


app = create_app()
