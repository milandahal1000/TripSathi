"""NPR estimates. Keep the quoted unit, the party multiplier and missing rates visible."""

from math import ceil

ROOM_SIZE = 2  # Budget sheet assumption for the two demo room allowances.


class Budget:
    def __init__(self, trip):
        self.trip = trip
        self.lines = []
        self.daily = [
            {"low": None, "high": None, "incomplete": False} for _ in range(trip.days)
        ]

    def charge(self, day, category, name, option=None, *, counts=None, reason=None):
        """A tariff is charged once even if the journey has multiple legs."""
        people = self.trip.party_size
        item = option or {}
        simulation = item.get("simulation")
        if simulation:
            item = {**item, **simulation, "charge_unit": simulation["unit"]}
        unit = item.get("charge_unit")
        capacity = None
        if unit in {
            "Person / one way",
            "Person / return",
            "Person / meal",
            "Person / from",
            "Person / entry",
            "Person / admission",
            "Person / ticket",
            "Person / guide day",
            "Person / visit",
        }:
            multiplier = people
        elif unit == "Room / night":
            capacity = (
                ROOM_SIZE if item["id"] in {"H09", "H10"} else item.get("capacity")
            )
            multiplier = ceil(people / capacity) if capacity else None
            if not capacity:
                reason = "Confirm the room occupancy and nightly price."
        elif unit and unit.startswith("Vehicle /"):
            capacity = item.get("capacity")
            if not capacity:
                reason = "Confirm vehicle capacity and the party fare."
            multiplier = ceil(people / capacity) if capacity else None
        elif unit == "Self-guided walk":
            multiplier = 1
        else:
            multiplier = None
        counts = counts or [1]
        quantity = sum(counts) * multiplier if multiplier else None
        low, high = item.get("low"), item.get("high")
        if (
            quantity is None
            or low is None
            or high is None
            or item.get("currency") != "NPR"
        ):
            reason = (
                reason
                or item.get("notes")
                or "Confirm the charge and its unit before travel."
            )
        for index, count in enumerate(counts, start=day - 1):
            total = self.daily[index]
            if reason:
                total["incomplete"] = True
            else:
                total["low"] = (total["low"] or 0) + count * multiplier * low
                total["high"] = (total["high"] or 0) + count * multiplier * high
                if simulation:
                    total["simulated"] = True
        assumed_price = simulation and simulation["rate_assumed"]
        self.lines.append(
            {
                "category": category,
                "name": name,
                "id": item.get("id"),
                "quantity": quantity,
                "capacity": capacity,
                "unit": unit,
                "rate_low": low,
                "rate_high": high,
                "evidence": "Simulated estimate"
                if assumed_price
                else item.get("evidence"),
                "source_url": None if assumed_price else item.get("source_url"),
                "checked_on": None if assumed_price else item.get("checked_on"),
                **({"simulation": simulation} if simulation else {}),
                "reason": reason,
                "low": None if reason else low * quantity,
                "high": None if reason else high * quantity,
            }
        )

    def categories(self):
        groups = []
        for name in ("Transport", "Lodging", "Activities", "Meals"):
            lines = [line for line in self.lines if line["category"] == name]
            if not lines:
                continue
            known = [line for line in lines if line["low"] is not None]
            groups.append(
                {
                    "name": name,
                    "lines": lines,
                    "incomplete": len(known) != len(lines),
                    **(
                        {"simulated": True}
                        if any("simulation" in l for l in known)
                        else {}
                    ),
                    "low": sum(row["low"] for row in known) if known else None,
                    "high": sum(row["high"] for row in known) if known else None,
                }
            )
        return groups

    def summary(self):
        known = [line for line in self.lines if not line["reason"]]
        low = sum(line["low"] for line in known)
        high = sum(line["high"] for line in known)
        people = self.trip.party_size
        budget = self.trip.budget_npr
        catalog = [line for line in known if "simulation" not in line]
        simulated = len(catalog) < len(known)
        if simulated or len(known) != len(self.lines):
            status = "incomplete"
        elif low > budget:
            status = "over"
        elif high > budget:
            status = "range"
        else:
            status = "within"
        return {
            **(
                {
                    "simulated": True,
                    "catalog_subtotal": {
                        key: sum(line[key] for line in catalog) if catalog else None
                        for key in ("low", "high")
                    },
                    "unresolved": [
                        line["name"] for line in self.lines if line["reason"]
                    ],
                }
                if simulated
                else {}
            ),
            "status": status,
            "low": low if known else None,
            "high": high if known else None,
            "per_person_low": (low + people // 2) // people if known else None,
            "per_person_high": (high + people // 2) // people if known else None,
            "remaining": budget - high if status == "within" else None,
            "shortfall": max(0, low - budget),
            "possible_overrun": high - budget if low <= budget < high else None,
        }
