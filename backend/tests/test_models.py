"""Tests for the reconciled core database metadata."""

from app.db.base import Base
from app.models import Destination, DestinationMonth, Itinerary, ItineraryItem, User


def test_core_model_tables_are_registered() -> None:
    assert set(Base.metadata.tables) == {
        "users",
        "ratings",
        "destinations",
        "destination_months",
        "itineraries",
        "itinerary_items",
    }


def test_destination_preserves_source_and_nullable_estimates() -> None:
    columns = Destination.__table__.columns

    assert columns.id.type.length == 20
    assert columns.id.primary_key
    assert columns.estimated_daily_cost_npr.nullable
    assert columns.visit_duration_minutes.nullable
    assert columns.source_reference.nullable
    assert columns.source_url.nullable
    assert columns.source_license.nullable
    assert columns.cost_assumption.nullable
    assert not columns.tags.nullable
    assert not columns.verified_fields.nullable


def test_destination_month_requires_explicit_suitability_value() -> None:
    table = DestinationMonth.__table__
    primary_key = {column.name for column in table.primary_key.columns}

    assert primary_key == {"destination_id", "month"}
    assert not table.columns.suitability.nullable
    assert table.columns.suitability.server_default.arg == "unknown"
    assert any(
        "suitability IN ('suitable', 'unsuitable', 'unknown')"
        in str(constraint.sqltext)
        for constraint in table.constraints
        if hasattr(constraint, "sqltext")
    )


def test_itinerary_items_keep_cost_and_time_snapshots() -> None:
    columns = ItineraryItem.__table__.columns

    assert not columns.day_number.nullable
    assert not columns.position_in_day.nullable
    assert columns.visit_minutes.nullable
    assert columns.travel_minutes.nullable
    assert columns.estimated_cost_npr.nullable
    assert Itinerary.__table__.columns.planning_assumptions.nullable is False


def test_user_email_phone_google_and_role_constraints_are_registered() -> None:
    assert User.__table__.columns.token_version.server_default.arg == "0"
    assert not User.__table__.columns.token_version.nullable
    assert User.__table__.columns.email.unique is None
    assert User.__table__.columns.email.nullable
    assert User.__table__.columns.phone_number.nullable
    assert User.__table__.columns.google_subject.nullable
    assert User.__table__.columns.password_hash.nullable
    assert any(
        constraint.name == "uq_users_email" for constraint in User.__table__.constraints
    )
    assert any(
        constraint.name == "uq_users_phone_number"
        for constraint in User.__table__.constraints
    )
    assert any(
        constraint.name == "uq_users_google_subject"
        for constraint in User.__table__.constraints
    )
    assert any(
        constraint.name == "ck_users_phone_e164"
        for constraint in User.__table__.constraints
    )
    assert any(
        constraint.name == "ck_users_email_normalized"
        for constraint in User.__table__.constraints
    )
