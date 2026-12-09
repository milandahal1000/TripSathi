"""Allow phone login and Google Identity Services accounts.

Revision ID: 20261209_03
Revises: 20261209_02
Create Date: 2026-12-09
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261209_03"
down_revision: str | None = "20261209_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Keep existing email accounts while adding alternative sign-in methods."""

    op.alter_column("users", "email", existing_type=sa.String(320), nullable=True)
    op.alter_column(
        "users", "password_hash", existing_type=sa.String(255), nullable=True
    )
    op.add_column("users", sa.Column("phone_number", sa.String(16), nullable=True))
    op.add_column("users", sa.Column("google_subject", sa.String(255), nullable=True))
    op.drop_constraint("ck_users_email_normalized", "users", type_="check")
    op.create_check_constraint(
        "ck_users_email_normalized",
        "users",
        "email IS NULL OR email = lower(trim(email))",
    )
    op.create_check_constraint(
        "ck_users_login_identifier",
        "users",
        "email IS NOT NULL OR phone_number IS NOT NULL OR google_subject IS NOT NULL",
    )
    op.create_check_constraint(
        "ck_users_phone_e164",
        "users",
        "phone_number IS NULL OR phone_number ~ '^[+][1-9][0-9]{7,14}$'",
    )
    op.create_check_constraint(
        "ck_users_auth_method",
        "users",
        "password_hash IS NOT NULL OR google_subject IS NOT NULL",
    )
    op.create_unique_constraint("uq_users_phone_number", "users", ["phone_number"])
    op.create_unique_constraint("uq_users_google_subject", "users", ["google_subject"])


def downgrade() -> None:
    """Refuse downgrade if it would discard accounts or authentication methods."""

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM users
                WHERE email IS NULL OR phone_number IS NOT NULL
                   OR google_subject IS NOT NULL OR password_hash IS NULL
            ) THEN
                RAISE EXCEPTION 'Cannot downgrade while phone or Google accounts exist';
            END IF;
        END;
        $$
        """
    )
    op.drop_constraint("uq_users_google_subject", "users", type_="unique")
    op.drop_constraint("uq_users_phone_number", "users", type_="unique")
    op.drop_constraint("ck_users_phone_e164", "users", type_="check")
    op.drop_constraint("ck_users_auth_method", "users", type_="check")
    op.drop_constraint("ck_users_login_identifier", "users", type_="check")
    op.drop_constraint("ck_users_email_normalized", "users", type_="check")
    op.create_check_constraint(
        "ck_users_email_normalized", "users", "email = lower(trim(email))"
    )
    op.drop_column("users", "google_subject")
    op.drop_column("users", "phone_number")
    op.alter_column(
        "users", "password_hash", existing_type=sa.String(255), nullable=False
    )
    op.alter_column("users", "email", existing_type=sa.String(320), nullable=False)
