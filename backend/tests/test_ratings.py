import pytest
from pydantic import ValidationError

from app.api.v1.ratings import StarRating
from app.models import Rating


def test_star_scale_and_unique_owner_destination_pair():
    for stars in range(6):
        assert StarRating(destination_id="D001", stars=stars).stars == stars
    assert [c.name for c in Rating.__table__.primary_key] == [
        "user_id",
        "destination_id",
    ]


@pytest.mark.parametrize("value", [-1, 6, 2.5, None, True, "5"])
def test_invalid_ratings(value):
    with pytest.raises(ValidationError):
        StarRating(destination_id="D001", stars=value)
