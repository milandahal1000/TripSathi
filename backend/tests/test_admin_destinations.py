"""Tests for administrator catalog CRUD and soft deletion."""

from datetime import UTC, datetime

from app.api.v1.admin_destinations import (
    create_destination,
    deactivate_destination,
    update_destination,
)
from app.models import Destination, User
from app.schemas.destinations import DestinationCreate, DestinationUpdate


class AdminSession:
    def __init__(self, destination: Destination | None = None) -> None:
        self.destination = destination
        self.commits = 0

    def add(self, destination: Destination) -> None:
        self.destination = destination

    def commit(self) -> None:
        self.commits += 1

    def refresh(self, _destination: Destination) -> None:
        return None

    def get(
        self, _model: type[Destination], _destination_id: str
    ) -> Destination | None:
        return self.destination


def _admin() -> User:
    return User(
        id=1,
        display_name="Administrator",
        email="admin@example.com",
        password_hash="unused",
        role="admin",
        token_version=0,
        is_active=True,
    )


def test_admin_can_create_and_update_destination() -> None:
    db = AdminSession()
    payload = DestinationCreate(
        id="D900",
        name_en="Test lake",
        tags=["Nature", "Lake"],
        latitude="27.123456",
        estimated_daily_cost_npr="1200.50",
    )
    created = create_destination(payload, _admin(), db)  # type: ignore[arg-type]

    assert created.id == "D900"
    assert created.tags == ["lake", "nature"]
    assert created.is_active is True
    updated = update_destination(
        "D900",
        DestinationUpdate(notes="Verified in field"),
        _admin(),
        db,  # type: ignore[arg-type]
    )

    assert updated.notes == "Verified in field"
    assert db.commits == 2


def test_admin_delete_soft_deactivates_destination() -> None:
    destination = Destination(
        id="D900",
        name_en="Test lake",
        tags=["nature"],
        verified_fields=[],
        data_status="unknown",
        is_active=True,
        updated_at=datetime(2026, 12, 9, tzinfo=UTC),
    )
    db = AdminSession(destination)

    response = deactivate_destination(
        "D900",
        _admin(),
        db,  # type: ignore[arg-type]
    )

    assert response.status_code == 204
    assert destination.is_active is False
    assert db.commits == 1


def test_admin_delete_is_idempotent_for_inactive_destination() -> None:
    destination = Destination(
        id="D900",
        name_en="Test lake",
        is_active=False,
        updated_at=datetime(2026, 12, 9, tzinfo=UTC),
    )
    db = AdminSession(destination)

    response = deactivate_destination(
        "D900",
        _admin(),
        db,  # type: ignore[arg-type]
    )

    assert response.status_code == 204
    assert db.commits == 0
