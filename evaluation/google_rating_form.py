"""Render one prepared anonymous packet as a private Apps Script function."""

import argparse
import csv
import json
from pathlib import Path
from uuid import UUID


def rating_script(packet: Path) -> str:
    manifest = json.loads((packet / "manifest.json").read_bytes())
    participant = manifest["participant"]
    code = str(UUID(participant["profile_id"]))
    if packet.name != code or participant["consented"] is not True:
        raise ValueError("Use the prepared packet folder for a consenting traveler")
    fields = ("destination_id", "name", "tags", "estimated_trip_npr")
    with (packet / "sheet.csv").open(encoding="utf-8-sig", newline="") as stream:
        places = [{key: row[key] for key in fields} for row in csv.DictReader(stream)]
    if not places:
        raise ValueError(
            "This packet has an empty pool. Keep it for the coverage report."
        )
    return (
        "function createTravelerRatings() {\n"
        f"  return ratingDraft_({json.dumps(code)}, {json.dumps(places)});\n"
        "}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    args = parser.parse_args()
    print(rating_script(args.packet))
