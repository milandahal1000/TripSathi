"""Write TripSathi's settlement extract to stdout from a GeoNames NP.zip archive."""

import csv
import sys
from io import TextIOWrapper
from zipfile import ZipFile


def extract(archive: str) -> None:
    with ZipFile(archive) as source, source.open("NP.txt") as data:
        rows = list(csv.reader(TextIOWrapper(data, encoding="utf-8"), delimiter="\t"))

    areas = {r[0]: r[2] for r in rows if r[7] in ("ADM2", "ADM3")}
    populated = {"PPLC", "PPLA", "PPLA2", "PPLA3", "PPLA4", "PPL"}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ["geoname_id", "name", "area", "longitude", "latitude", "aliases", "population"]
    )
    for row in sorted(rows, key=lambda r: (r[2], r[0])):
        place_id, native_name, ascii_name, alternates, lat, lon = row[:6]
        district, municipality = row[11:13]
        if row[7] not in populated or district not in areas:
            continue
        area = ", ".join(
            dict.fromkeys(areas[k] for k in (municipality, district) if k in areas)
        )
        aliases = dict.fromkeys(
            name
            for name in (native_name, *alternates.split(","))
            if name
            and name.casefold() != ascii_name.casefold()
            and (
                name == native_name
                or name.isascii()
                or any("\u0900" <= c <= "\u097f" for c in name)
            )
        )
        writer.writerow(
            [place_id, ascii_name, area, lon, lat, "|".join(aliases), row[14] or 0]
        )


if __name__ == "__main__":
    extract(sys.argv[1])
