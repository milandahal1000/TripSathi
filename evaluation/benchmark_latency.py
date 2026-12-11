"""Measure authenticated recommendation HTTP latency against a local stack."""

import argparse
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from time import perf_counter
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://localhost:8000/api/v1")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, nargs="+", default=[1, 4])
    args = parser.parse_args()
    if min(args.concurrency) < 1 or max(args.concurrency) > args.requests:
        parser.error(
            "Concurrency must be positive and no higher than the request count"
        )
    token = os.environ.get("TRIPSATHI_TOKEN")
    if not token:
        parser.error("Set TRIPSATHI_TOKEN to a local traveler's access token")

    def measure(i):
        month = 4 if i % 2 else None
        profile = {
            "budget_min_npr": 0,
            "budget_max_npr": 50000,
            "trip_days": 3,
            "interests": ["trekking"],
            "travel_month": month,
        }
        req = Request(
            args.api + "/recommendations",
            data=json.dumps(profile).encode(),
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json",
            },
        )
        start = perf_counter()
        with urlopen(req, timeout=15) as resp:
            body = resp.read()
        elapsed = (perf_counter() - start) * 1000
        result = json.loads(body)
        return {
            "month": month,
            "ms": round(elapsed, 3),
            "results": len(result["results"]),
            "index_fingerprint": result["catalog_fingerprint"],
            "active": result["active_destinations"],
        }

    first = measure(0)
    expected = (first["index_fingerprint"], first["active"])
    batches = []
    for workers in args.concurrency:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(measure, range(args.requests)))
        if any((r["index_fingerprint"], r["active"]) != expected for r in rows):
            raise ValueError("Catalog changed during the benchmark")
        times = sorted(r["ms"] for r in rows)
        batches.append(
            {
                "concurrency": workers,
                "requests": len(rows),
                "median_ms": median(times),
                "p95_ms": times[math.ceil(0.95 * len(times)) - 1],
                "max_ms": max(times),
                "over_3000_ms": sum(t > 3000 for t in times),
                "samples": [
                    {k: row[k] for k in ("month", "ms", "results")} for row in rows
                ],
            }
        )
    print(json.dumps({"first_request": first, "warm_batches": batches}, indent=2))


if __name__ == "__main__":
    main()
