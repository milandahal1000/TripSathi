"""Named origins from the gazetteer and the live destination catalog."""

from unittest.mock import Mock

from app.services.itineraries.places import find_starting_places


def test_kathmandu_resolves_to_the_city_before_a_catalog_landmark():
    db = Mock()
    db.execute.return_value = [
        (
            "D018",
            "Kathmandu Durbar Square",
            "काठमाडौं दरबार",
            "Kathmandu",
            85.307,
            27.704,
        )
    ]
    matches = find_starting_places("  KaThMaNdU  ", db)
    assert matches[0].id == "geonames-1283240" and matches[0].exact_match
    assert matches[0].coordinates == (85.3206, 27.70169)
    assert len([m for m in matches if m.exact_match]) == 1
    assert any(m.id == "D018" and not m.exact_match for m in matches)
    assert find_starting_places("काठमाडौं दरबार", db)[0].id == "D018"


def test_ambiguous_settlements_can_be_narrowed_by_area():
    db = Mock()
    db.execute.return_value = []
    matches = find_starting_places("bhojpur", db)
    assert len({m.area for m in matches if m.exact_match}) >= 2
    narrowed = find_starting_places("Bhojpur, Banke", db)
    assert narrowed and all("banke" in m.area.lower() for m in narrowed)
    assert find_starting_places("not-a-real-town-xyz", db) == []
    assert find_starting_places("  ", db) == []
