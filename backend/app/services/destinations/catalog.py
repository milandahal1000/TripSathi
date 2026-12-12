"""Database queries for the public destination catalog."""

from collections.abc import Sequence

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, with_expression

from app.models import Destination, DestinationMonth


def _planning_months():
    """Only offer months the planner can substantiate for this active place."""
    month = DestinationMonth
    return (
        select(month.month)
        .where(
            month.destination_id == Destination.id,
            month.suitability == "suitable",
            func.coalesce(
                func.nullif(func.trim(month.source_url), ""),
                func.trim(month.source_reference),
                "",
            )
            != "",
            Destination.estimated_daily_cost_npr.is_not(None),
            Destination.latitude.is_not(None),
            Destination.longitude.is_not(None),
        )
        .correlate(Destination)
    )


def _catalog_query():
    months = _planning_months().order_by(DestinationMonth.month)
    return select(Destination).options(
        with_expression(
            Destination.planning_months, func.array(months.scalar_subquery())
        )
    )


def _filters(
    *,
    query: str | None,
    province: str | None,
    tag: str | None,
    budget_tier: str | None,
    planning_only: bool,
) -> list[object]:
    conditions: list[object] = [Destination.is_active.is_(True)]

    if planning_only:
        conditions.append(_planning_months().exists())

    if query and query.strip():
        escaped = (
            query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        pattern = f"%{escaped}%"
        conditions.append(
            or_(
                Destination.name_en.ilike(pattern, escape="\\"),
                Destination.name_ne.ilike(pattern, escape="\\"),
                Destination.district.ilike(pattern, escape="\\"),
                Destination.province.ilike(pattern, escape="\\"),
            )
        )

    if province and province.strip():
        conditions.append(
            func.lower(Destination.province) == province.strip().casefold()
        )

    if tag and tag.strip():
        conditions.append(Destination.tags.contains([tag.strip().casefold()]))

    if budget_tier and budget_tier.strip():
        conditions.append(
            func.lower(Destination.daily_budget_tier) == budget_tier.strip().casefold()
        )

    return conditions


def destination_list_statement(
    *,
    query: str | None = None,
    province: str | None = None,
    tag: str | None = None,
    budget_tier: str | None = None,
    planning_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> Select[tuple[Destination]]:
    """Build an active-catalog query with stable ordering and pagination."""

    return (
        _catalog_query()
        .where(
            *_filters(
                query=query,
                province=province,
                tag=tag,
                budget_tier=budget_tier,
                planning_only=planning_only,
            )
        )
        .order_by(Destination.name_en.asc(), Destination.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )


def destination_count_statement(
    *,
    query: str | None = None,
    province: str | None = None,
    tag: str | None = None,
    budget_tier: str | None = None,
    planning_only: bool = False,
) -> Select[tuple[int]]:
    """Build a matching active-catalog count query independent of pagination."""

    matching_ids = (
        select(Destination.id)
        .where(
            *_filters(
                query=query,
                province=province,
                tag=tag,
                budget_tier=budget_tier,
                planning_only=planning_only,
            )
        )
        .subquery()
    )
    return select(func.count()).select_from(matching_ids)


def list_destinations(
    session: Session,
    *,
    query: str | None = None,
    province: str | None = None,
    tag: str | None = None,
    budget_tier: str | None = None,
    planning_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> tuple[Sequence[Destination], int]:
    """Return a page and total count using the same filter set."""

    filters = {
        "query": query,
        "province": province,
        "tag": tag,
        "budget_tier": budget_tier,
        "planning_only": planning_only,
    }
    items = session.scalars(
        destination_list_statement(**filters, page=page, page_size=page_size)
    ).all()
    total = session.scalar(destination_count_statement(**filters)) or 0
    return items, total


def get_active_destination(session: Session, destination_id: str) -> Destination | None:
    """Get a destination by its public ID, hiding soft-deleted records."""

    statement = _catalog_query().where(
        Destination.id == destination_id,
        Destination.is_active.is_(True),
    )
    return session.scalar(statement)
