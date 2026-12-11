"""Read the public, active catalog fields used by both online and offline ranking."""

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models import Destination, DestinationMonth
from app.services.recommendations.ranking import CatalogRecord


def catalog_records(db: Session, month: int | None) -> list[CatalogRecord]:
    query = select(
        Destination.id,
        Destination.name_en.label("name"),
        Destination.tags,
        Destination.estimated_daily_cost_npr.label("daily_cost"),
        Destination.cost_assumption,
    ).where(Destination.is_active)
    if month is not None:
        query = query.outerjoin(
            DestinationMonth,
            and_(
                DestinationMonth.destination_id == Destination.id,
                DestinationMonth.month == month,
            ),
        ).add_columns(
            DestinationMonth.suitability,
            func.coalesce(
                func.nullif(func.trim(DestinationMonth.source_url), ""),
                DestinationMonth.source_reference,
            ).label("month_source"),
        )
    return [CatalogRecord(**row) for row in db.execute(query).mappings()]
