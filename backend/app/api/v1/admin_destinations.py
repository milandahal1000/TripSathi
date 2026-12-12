"""Administrator-only destination catalog management."""

from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.db.session import get_db
from app.models import Destination, User
from app.schemas import DestinationPage, DestinationRead
from app.schemas.destinations import DestinationCreate, DestinationUpdate

router = APIRouter(prefix="/admin/destinations", tags=["admin destinations"])
AdminUser = Annotated[User, Depends(get_current_admin)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=DestinationPage)
def list_admin_destinations(
    _admin: AdminUser,
    db: DbSession,
    include_inactive: bool = False,
    q: Annotated[str, Query(max_length=120)] = "",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> DestinationPage:
    """List the catalog with optional visibility of soft-deleted records."""

    filters = []
    if not include_inactive:
        filters.append(Destination.is_active.is_(True))
    if term := q.strip():
        filters.append(
            or_(
                column.icontains(term, autoescape=True)
                for column in (
                    Destination.id,
                    Destination.name_en,
                    Destination.name_ne,
                    Destination.district,
                    Destination.province,
                )
            )
        )
    statement = select(Destination).where(*filters)
    count_statement = select(func.count()).select_from(Destination).where(*filters)
    items = db.scalars(
        statement.order_by(Destination.name_en.asc(), Destination.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    total = db.scalar(count_statement) or 0
    return DestinationPage(
        items=[DestinationRead.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size),
    )


@router.post(
    "",
    response_model=DestinationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_destination(
    payload: DestinationCreate,
    _admin: AdminUser,
    db: DbSession,
) -> Destination:
    """Add one destination after strict input validation."""

    destination = Destination(**payload.model_dump(), is_active=True)
    db.add(destination)
    try:
        db.commit()
        db.refresh(destination)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A destination with that ID already exists.",
        ) from error
    return destination


@router.get("/{destination_id}", response_model=DestinationRead)
def get_admin_destination(
    destination_id: str,
    _admin: AdminUser,
    db: DbSession,
) -> Destination:
    """Read a destination by ID, including inactive records."""

    destination = db.get(Destination, destination_id)
    if destination is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination not found.",
        )
    return destination


@router.patch("/{destination_id}", response_model=DestinationRead)
def update_destination(
    destination_id: str,
    payload: DestinationUpdate,
    _admin: AdminUser,
    db: DbSession,
) -> Destination:
    """Update supplied fields without changing the destination ID or active flag."""

    destination = db.get(Destination, destination_id)
    if destination is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination not found.",
        )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(destination, field, value)
    db.commit()
    db.refresh(destination)
    return destination


@router.delete("/{destination_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_destination(
    destination_id: str,
    _admin: AdminUser,
    db: DbSession,
) -> Response:
    """Soft-delete a destination so saved itinerary references remain valid."""

    destination = db.get(Destination, destination_id)
    if destination is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination not found.",
        )
    if destination.is_active:
        destination.is_active = False
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
