"""Profile writes must not grant roles or bypass authentication."""

from unittest.mock import Mock

import pytest
from fastapi import HTTPException, Response
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.api.v1.auth import update_profile
from app.models import User
from app.schemas.auth import ProfileUpdate

DETAILS = {"display_name": "Asha", "email": "asha@example.test", "phone_number": None}


@pytest.mark.parametrize(
    "invalid",
    [{"role": "admin"}, {"user_id": 4}, {"email": None}, {"phone_number": "123"}],
)
def test_invalid_profile(invalid):
    with pytest.raises(ValidationError):
        ProfileUpdate(**{**DETAILS, **invalid})


def test_google_account_cannot_switch_linked_email_or_add_unverified_login():
    user = User(**DETAILS, google_subject="subject", is_active=True)
    db = Mock()
    for change in [{"email": "other@example.test"}, {"phone_number": "+9779812345678"}]:
        with pytest.raises(HTTPException) as error:
            update_profile(ProfileUpdate(**{**DETAILS, **change}), user, db, Response())
        assert error.value.status_code == 403
    db.commit.assert_not_called()


def test_duplicate_contact_rolls_back():
    db = Mock()
    db.commit.side_effect = IntegrityError("update", {}, ValueError())
    user = User(**DETAILS, is_active=True)
    with pytest.raises(HTTPException) as error:
        update_profile(ProfileUpdate(**DETAILS), user, db, Response())
    assert error.value.status_code == 409
    db.rollback.assert_called_once()
