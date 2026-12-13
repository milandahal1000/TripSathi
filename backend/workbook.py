"""Extract only the five catalog sheets and their check date from the workbook."""

import json
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

SNAPSHOT = Path(__file__).with_name("data") / "catalog.json"
SHEETS = {
    "Destinations": "ID|Base|District|Planning hub|Interest tags|Destination description|Access from Kathmandu|Source URL",
    "Nearby Places": "ID|Base|Nearby place|Interests|Distance / endpoint|Travel or visit time|How to get there|Related IDs|Planning notes|Source URL",
    "Transport": "ID|Base|Route|Mode|Low / from NPR|High NPR|Charge unit|Travel time|Evidence|Fare details|Source URL",
    "Activities": "ID|Base|Activity|Interest|Visitor category|Low / from NPR|High NPR|Charge unit|Minutes|Evidence|Inclusions and notes|Source URL",
    "Stays and Meals": "ID|Base|Type|Property or cost|Area|Low / from NPR|High NPR|Charge unit|Evidence|Rate details|Source URL",
}


def read_workbook(path):
    book = load_workbook(path, read_only=True)
    try:
        checked = book["Budget"]["A3"].value.split("Sources checked ")[-1]
        data = {"checked_on": datetime.strptime(checked, "%d %b %Y").date().isoformat()}
        for sheet, header in SHEETS.items():
            rows = book[sheet].iter_rows(min_row=5, values_only=True)
            if list(next(rows)) != header.split("|"):
                raise ValueError(f"{sheet} has unexpected columns")
            data[sheet] = [list(row) for row in rows if any(v is not None for v in row)]
        return data
    finally:
        book.close()


if __name__ == "__main__":
    data = read_workbook(sys.argv[1])
    print(json.dumps(data, ensure_ascii=False, indent=2))
