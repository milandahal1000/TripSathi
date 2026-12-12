"""Serve traveler recommendations against one current snapshot of active records."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models import Rating, User
from app.schemas.recommendations import RecommendationResult, TravelerProfile
from app.services.recommendations.catalog import catalog_records
from app.services.recommendations.ranking import (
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
    try:
        return recommend(index, catalog_records(db, profile.travel_month), profile)
    except StaleIndexError as error:
        raise HTTPException(503, "Catalog has changed. Try again shortly.") from error
