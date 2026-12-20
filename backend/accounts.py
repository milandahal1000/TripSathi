"""Account data is separate from the replaceable travel catalog."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    LargeBinary,
    MetaData,
    String,
    Table,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData()
accounts = Table(
    "accounts",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", String(80), nullable=False),
    Column("email", String(254), unique=True, nullable=False),
    Column("password_hash", String(255)),
    Column("google_sub", String(255), unique=True),
    Column(
        "created_at", DateTime(timezone=True), nullable=False, server_default=func.now()
    ),
    CheckConstraint(
        "password_hash IS NOT NULL OR google_sub IS NOT NULL", name="login_method"
    ),
)
sessions = Table(
    "account_sessions",
    metadata,
    Column("digest", LargeBinary, primary_key=True),
    Column("account_id", ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False, index=True),
)

# Only the offline management command can grant roles. An account's email can change.
administrators = Table(
    "administrators",
    metadata,
    Column(
        "account_id", ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True
    ),
)

saved_trips = Table(
    "saved_trips",
    metadata,
    Column(
        "account_id", ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True
    ),
    Column("version", String(64), primary_key=True),
    Column("itinerary", JSONB, nullable=False),
    Column(
        "saved_at", DateTime(timezone=True), nullable=False, server_default=func.now()
    ),
)
