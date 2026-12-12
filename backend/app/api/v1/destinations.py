"""Public destination catalog endpoints."""

from math import ceil
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas import DestinationPage, DestinationRead
from app.services.destinations.catalog import (
    get_active_destination,
    list_destinations,
)

router = APIRouter(prefix="/destinations", tags=["destinations"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=DestinationPage)
def browse_destinations(
    db: DbSession,
    q: Annotated[str | None, Query(max_length=120)] = None,
    province: Annotated[str | None, Query(max_length=120)] = None,
    tag: Annotated[str | None, Query(max_length=80)] = None,
    budget_tier: Literal["low", "medium", "high"] | None = None,
    planning_only: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> DestinationPage:
    """Search and filter active destinations with bounded pagination."""

    items, total = list_destinations(
        db,
        query=q,
        province=province,
        tag=tag,
        budget_tier=budget_tier,
        planning_only=planning_only,
        page=page,
        page_size=page_size,
    )
    return DestinationPage(
        items=[DestinationRead.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size),
    )


@router.get("/{destination_id}", response_model=DestinationRead)
def destination_detail(destination_id: str, db: DbSession) -> DestinationRead:
    """Return one active destination, or a generic not-found response."""

    destination = get_active_destination(db, destination_id)
    if destination is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination not found.",
        )
    return DestinationRead.model_validate(destination)
