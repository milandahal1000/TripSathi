"""Operational counts only. Anonymous survey judgments live outside the app."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.db.session import get_db
from app.models import Destination, Itinerary, ItineraryItem, Rating, User

router = APIRouter(prefix="/admin", tags=["admin dashboard"])


class CountByName(BaseModel):
    name: str
    count: int


class Dashboard(BaseModel):
    registered_users: int
    total_destinations: int
    active_destinations: int
    saved_trips: int
    rating_count: int
    average_rating: float | None
    provinces: list[CountByName]
    most_saved: list[CountByName]


@router.get("/dashboard")
def dashboard(
    _admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    response: Response,
) -> Dashboard:
    response.headers["Cache-Control"] = "no-store"
    counts = db.execute(
        select(
            select(func.count(User.id)).scalar_subquery(),
            select(func.count(Destination.id)).scalar_subquery(),
            select(func.count(Itinerary.id)).scalar_subquery(),
            func.count(Rating.stars),
            func.avg(Rating.stars),
        )
    ).one()
    province_count = func.count(Destination.id)
    provinces = db.execute(
        select(Destination.province, province_count)
        .where(Destination.is_active)
        .group_by(Destination.province)
        .order_by(province_count.desc(), Destination.province)
    )
    coverage = [
        CountByName(name=name or "Unspecified", count=count)
        for name, count in provinces
    ]
    saves = func.count(distinct(ItineraryItem.itinerary_id))
    popular = db.execute(
        select(Destination.name_en, saves)
        .join(ItineraryItem)
        .group_by(Destination.id)
        .order_by(saves.desc(), Destination.name_en, Destination.id)
        .limit(5)
    )
    return Dashboard(
        registered_users=counts[0],
        total_destinations=counts[1],
        active_destinations=sum(row.count for row in coverage),
        saved_trips=counts[2],
        rating_count=counts[3],
        average_rating=counts[4],
        provinces=coverage,
        most_saved=[CountByName(name=name, count=count) for name, count in popular],
    )
