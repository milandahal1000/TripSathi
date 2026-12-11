"""Serve traveler recommendations against one current snapshot of active records."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models import Destination, DestinationMonth, Rating, User
from app.schemas.recommendations import RecommendationResult, TravelerProfile
from app.services.recommendations.ranking import (
    CatalogRecord,
    StaleIndexError,
    recommend,
)

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.post("")
def recommendations(
    profile: TravelerProfile,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> RecommendationResult:
    result = current_recommendations(profile, request, db)
    if result.results:
        ids = [row.destination_id for row in result.results]
        ratings = dict(
            db.execute(
                select(Rating.destination_id, Rating.stars).where(
                    Rating.user_id == user.id, Rating.destination_id.in_(ids)
                )
            ).all()
        )
        for row in result.results:
            row.your_rating = ratings.get(row.destination_id)
    return result


def current_recommendations(
    profile: TravelerProfile, request: Request, db: Session
) -> RecommendationResult:
    index = request.app.state.recommendation_index
    if index is None:
        raise HTTPException(503, "Recommendation index unavailable. Try again shortly.")
    query = select(
        Destination.id,
        Destination.name_en.label("name"),
        Destination.tags,
        Destination.estimated_daily_cost_npr.label("daily_cost"),
        Destination.cost_assumption,
    ).where(Destination.is_active)
    if profile.travel_month is not None:
        query = query.outerjoin(
            DestinationMonth,
            and_(
                DestinationMonth.destination_id == Destination.id,
                DestinationMonth.month == profile.travel_month,
            ),
        ).add_columns(
            DestinationMonth.suitability,
            func.coalesce(
                func.nullif(func.trim(DestinationMonth.source_url), ""),
                DestinationMonth.source_reference,
            ).label("month_source"),
        )
    records = [CatalogRecord(**row) for row in db.execute(query).mappings()]
    try:
        return recommend(index, records, profile)
    except StaleIndexError as error:
        raise HTTPException(503, "Catalog has changed. Try again shortly.") from error
