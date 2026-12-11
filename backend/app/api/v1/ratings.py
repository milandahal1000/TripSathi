"""Store the signed-in traveler's current recommendation rating."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.api.dependencies import DbSession, get_current_user
from app.models import Destination, Rating, User

router = APIRouter(prefix="/ratings", tags=["ratings"])


class StarRating(BaseModel):
    model_config = ConfigDict(extra="forbid")
    destination_id: str = Field(min_length=1, max_length=20)
    stars: int = Field(ge=0, le=5, strict=True)


@router.post("")
def rate_recommendation(
    payload: StarRating, user: Annotated[User, Depends(get_current_user)], db: DbSession
) -> StarRating:
    active = db.scalar(
        select(Destination.id).where(
            Destination.id == payload.destination_id, Destination.is_active
        )
    )
    if active is None:
        raise HTTPException(404, "Destination is unavailable.")
    stmt = insert(Rating).values(user_id=user.id, **payload.model_dump())
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=[Rating.user_id, Rating.destination_id],
            set_={"stars": stmt.excluded.stars, "updated_at": func.now()},
        )
    )
    db.commit()
    return payload
