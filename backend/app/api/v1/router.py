"""Versioned API router."""

from fastapi import APIRouter

from app.api.v1.admin_dashboard import router as admin_dashboard_router
from app.api.v1.admin_destinations import router as admin_destinations_router
from app.api.v1.auth import router as auth_router
from app.api.v1.destinations import router as destinations_router
from app.api.v1.health import router as health_router
from app.api.v1.itineraries import router as itineraries_router
from app.api.v1.ratings import router as ratings_router
from app.api.v1.recommendations import router as recommendations_router
from app.api.v1.saved_trips import router as saved_trips_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(destinations_router)
api_router.include_router(admin_dashboard_router)
api_router.include_router(admin_destinations_router)
api_router.include_router(recommendations_router)
api_router.include_router(itineraries_router)
api_router.include_router(ratings_router)
api_router.include_router(saved_trips_router)
